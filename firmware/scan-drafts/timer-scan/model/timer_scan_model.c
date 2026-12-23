// Host-side model of TMR1, the ADC, the DMA channels and the GPIO ports around libhmk's AT32F405 analog driver
// built with ADC_MUX_TIMER_SCAN. Time is counted in HCLK cycles (216 MHz); the hardware model advances one cycle
// at a time, and every mocked SDK call costs the processor a few cycles, so the driver code and the "hardware" run
// against each other the way they would on the chip.
//
// What the model assumes about the chip (none of this was verified on hardware):
//  - TMR1 overflow -> TRGOUT -> the ADC starts its ordinary sequence ADC_LAT cycles later, if it is idle
//  - each conversion samples for the configured sample time, then converts for 12.5 ADC clock cycles (8 HCLK each)
//  - a compare match raises a DMA request when the channel's DMA request is enabled; the DMA write lands DMA_LAT
//    cycles later; a write to a GPIO set/clear register sets the low-half bits and clears the high-half bits
//  - DMA loop mode reloads the counter and starts again from the base address
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "hardware/hardware.h"
#include "at32f402_405.h"
#include ANALOG_C

#ifndef ADC_LAT
#define ADC_LAT 16 /* 2 ADC clock cycles */
#endif
#ifndef DMA_LAT
#define DMA_LAT 6
#endif
#ifndef CALL_COST
#define CALL_COST 12
#endif
#ifndef STALL_PROB
#define STALL_PROB 4 /* one analog_task call in 4 is interrupted, for up to 90 us, between two of its register reads */
#endif
#ifndef LOOP_US
#define LOOP_US 50
#endif
#define WAIT_TICKS (2U * scan_period) /* lower bound of timer_scan_wait: two cycles per iteration */
#define US(t) ((double)(t) * 1e6 / F_CPU)

static uint64_t now;
/* ---- select groups, as wired ---- */
static gpio_type *portsA[] = ADC_MUX_SELECT_PORTS; static uint16_t pinsA[] = ADC_MUX_SELECT_PINS;
#if defined(ADC_MUX_SELECT_PINS_B)
static gpio_type *portsB[] = ADC_MUX_SELECT_PORTS_B; static uint16_t pinsB[] = ADC_MUX_SELECT_PINS_B;
#define NGROUPS 2
#else
#define NGROUPS 1
#endif
static uint16_t odt[8];                       /* output data of GPIOA.. */
static int sel[2]; static uint64_t tchange[2]; /* selected channel of each group and when it last changed */
static int port_index(gpio_type *g) { return (int)(((uintptr_t)g - (uintptr_t)GPIOA) / 0x400); }
static int sampling_group = -1; static int sample_spoiled;
static void pins_changed(void) {
  for (int g = 0; g < NGROUPS; g++) {
    int v = 0;
    for (int i = 0; i < ADC_NUM_MUX_SELECT_PINS; i++) {
#if defined(ADC_MUX_SELECT_PINS_B)
      gpio_type *p = g ? portsB[i] : portsA[i]; uint16_t pin = g ? pinsB[i] : pinsA[i];
#else
      gpio_type *p = portsA[i]; uint16_t pin = pinsA[i];
#endif
      if (odt[port_index(p)] & pin) v |= 1 << i;
    }
    if (v != sel[g]) { sel[g] = v; tchange[g] = now; if (sampling_group == g) sample_spoiled = 1; }
  }
}
/* ---- timer ---- */
static struct { int en; uint32_t cval, period, cdt[4], iden; int primary; } tm;
/* ---- adc ---- */
static struct { int en, trig, dma, busy, n, k; uint64_t t0; int samp[16]; int s_sel; uint16_t odt; } ad;
static const int samp_ticks[] = {12, 60, 108, 228, 332, 444, 572, 1916};
/* ---- dma ---- */
static struct { int en, dir, loop, mw; uint32_t maddr, paddr, cnt, reload, idx; int req; } dc[8];
static uint32_t dma_sts;
static struct { uint64_t due; int ch; } pend[16]; static int npend;
/* ---- statistics and faults ---- */
static uint64_t n_trig, n_trig_ignored, n_samples, n_spoiled, n_write[8], min_settle = ~0ull, t_first_trig, t_last_trig, n_steps;
static long drop_trigger = -1, drop_write = -1, n_write_req; static int stall_prob = 0, trigger_dead = 0;

static int dma_index(dma_channel_type *c) { return (int)(((uintptr_t)c - (uintptr_t)DMA1_CHANNEL1) / 0x14) + 1; }
static void dma_transfer(int ch, uint16_t value) {
  if (!dc[ch].en) return;
  if (dc[ch].dir) { /* memory to peripheral: a GPIO set/clear register */
    uint32_t word = ((uint32_t *)(uintptr_t)dc[ch].maddr)[dc[ch].idx];
    uint32_t base = dc[ch].paddr & ~0x3FFu, off = dc[ch].paddr & 0x3FFu;
    if (off != 0x18 || dc[ch].mw != 2) { printf("DMA write to something that is not a GPIO set/clear register\n"); exit(2); }
    int p = (int)((base - (uint32_t)(uintptr_t)GPIOA) / 0x400);
    odt[p] = (uint16_t)((odt[p] & ~(word >> 16)) | (word & 0xFFFF));
    n_write[ch]++; pins_changed();
  } else {
    if (dc[ch].paddr != (uint32_t)(uintptr_t)&ADC1->odt || dc[ch].mw != 1) { printf("ADC DMA channel misconfigured\n"); exit(2); }
    ((uint16_t *)(uintptr_t)dc[ch].maddr)[dc[ch].idx] = value;
  }
  dc[ch].idx++;
  if (--dc[ch].cnt == 0) { dma_sts |= 2u << ((ch - 1) * 4); if (dc[ch].loop) { dc[ch].cnt = dc[ch].reload; dc[ch].idx = 0; } else dc[ch].en = 0; }
}
static void dma_request(int id) {
  for (int ch = 1; ch <= 7; ch++) if (dc[ch].req == id && dc[ch].en) { pend[npend].due = now + DMA_LAT; pend[npend].ch = ch; npend++; }
}
static void adc_trigger(void) {
  if (!ad.en || ad.trig != ADC12_ORDINARY_TRIG_TMR1TRGOUT) return;
  n_trig++;
  if (trigger_dead) return;
  if ((long)n_trig == drop_trigger) return;
  if (ad.busy) { n_trig_ignored++; return; }
  if (!t_first_trig) t_first_trig = now; t_last_trig = now; n_steps++;
  ad.busy = 1; ad.k = 0; ad.t0 = now + ADC_LAT;
}
static void tick(void) {
  now++;
  if (tm.en) {
    if (++tm.cval >= tm.period) { tm.cval = 0; if (tm.primary == TMR_PRIMARY_SEL_OVERFLOW) adc_trigger(); }
    static const int id[4] = {DMAMUX_DMAREQ_ID_TMR1_CH1, DMAMUX_DMAREQ_ID_TMR1_CH2, DMAMUX_DMAREQ_ID_TMR1_CH3, DMAMUX_DMAREQ_ID_TMR1_CH4};
    static const uint32_t rq[4] = {TMR_C1_DMA_REQUEST, TMR_C2_DMA_REQUEST, TMR_C3_DMA_REQUEST, TMR_C4_DMA_REQUEST};
    for (int c = 0; c < 4; c++) if (tm.cval == tm.cdt[c] && (tm.iden & rq[c])) {
      if (++n_write_req == drop_write) continue;
      dma_request(id[c]);
    }
  }
  for (int i = 0; i < npend;) if (pend[i].due <= now) { int ch = pend[i].ch; pend[i] = pend[--npend]; dma_transfer(ch, 0); } else i++;
  if (ad.busy && now >= ad.t0) {
    /* ad.t0 is the start of the current conversion: sample, then convert for 12.5 ADC clock cycles */
    if (now == ad.t0 + (uint64_t)ad.samp[ad.k] + 100) { /* end of conversion: result out, next conversion starts at once */
      if (ad.dma) dma_transfer(1, ad.odt);
      if (++ad.k == ad.n) ad.busy = 0; else ad.t0 = now;
    }
    if (ad.busy && now == ad.t0) {
      int g = (NGROUPS == 2 && ad.k >= ad.n / 2) ? 1 : 0;
      sampling_group = g; sample_spoiled = 0; ad.s_sel = sel[g]; n_samples++;
      if (n_samples > 12 && now - tchange[g] < min_settle) min_settle = now - tchange[g];
    }
    if (ad.busy && now == ad.t0 + (uint64_t)ad.samp[ad.k]) {
      sampling_group = -1; if (sample_spoiled) n_spoiled++;
      ad.odt = (uint16_t)(sample_spoiled ? 9999 : 1000 + ad.k * 10 + ad.s_sel);
    }
  }
}
static void cpu(uint64_t n) { while (n--) tick(); }

/* ---- mocked SDK ---- */
static int wait1, wait2;
void crm_periph_clock_enable(crm_periph_clock_type v, confirm_state s) { cpu(CALL_COST); }
void adc_clock_div_set(adc_div_type d) { if (d != ADC_DIV_8) { printf("model expects ADC_DIV_8\n"); exit(2); } }
void adc_reset(adc_type *a) {}
void adc_base_default_para_init(adc_base_config_type *s) { memset(s, 0, sizeof *s); }
void adc_base_config(adc_type *a, adc_base_config_type *s) { ad.n = s->ordinary_channel_length; if (!s->sequence_mode || s->repeat_mode) { printf("model expects sequence mode without repeat\n"); exit(2); } }
void adc_ordinary_channel_set(adc_type *a, adc_channel_select_type ch, uint8_t seq, adc_sampletime_select_type t) { ad.samp[seq - 1] = samp_ticks[t]; }
void gpio_default_para_init(gpio_init_type *s) { memset(s, 0, sizeof *s); }
void gpio_init(gpio_type *g, gpio_init_type *s) {}
void gpio_bits_write(gpio_type *g, uint16_t pins, confirm_state st) { cpu(CALL_COST); int p = port_index(g); if (st) odt[p] |= pins; else odt[p] &= (uint16_t)~pins; pins_changed(); wait2 = 1; }
void adc_ordinary_conversion_trigger_set(adc_type *a, adc_ordinary_trig_select_type t, confirm_state s) { ad.trig = s ? (int)t : -1; }
void dmamux_enable(dma_type *d, confirm_state s) {}
void dmamux_init(dmamux_channel_type *c, dmamux_requst_id_sel_type r) { int ch = (int)(((uintptr_t)c - (uintptr_t)DMA1MUX_CHANNEL1) / 4) + 1; dc[ch].req = (int)r; cpu(CALL_COST); }
void tmr_base_init(tmr_type *t, uint32_t pr, uint32_t div) { if (t != TMR1 || div) exit(2); tm.period = pr + 1; tm.cval = 0; if (tm.primary == TMR_PRIMARY_SEL_OVERFLOW) adc_trigger(); }
void tmr_cnt_dir_set(tmr_type *t, tmr_count_mode_type d) {}
void tmr_channel_dma_select(tmr_type *t, tmr_dma_request_source_type s) { if (s != TMR_DMA_REQUEST_BY_CHANNEL) exit(2); }
void tmr_channel_value_set(tmr_type *t, tmr_channel_select_type c, uint32_t v) { tm.cdt[c / 2] = v; }
void tmr_primary_mode_select(tmr_type *t, tmr_primary_select_type p) { tm.primary = (int)p; }
void adc_dma_mode_enable(adc_type *a, confirm_state s) { ad.dma = s; }
void adc_enable(adc_type *a, confirm_state s) { ad.en = s; }
void adc_calibration_init(adc_type *a) {}
flag_status adc_calibration_init_status_get(adc_type *a) { return RESET; }
void adc_calibration_start(adc_type *a) {}
flag_status adc_calibration_status_get(adc_type *a) { return RESET; }
void tmr_counter_enable(tmr_type *t, confirm_state s) { cpu(CALL_COST); tm.en = s; if (!s) wait1 = 1; }
void dma_reset(dma_channel_type *c) { if (wait1) { wait1 = 0; cpu(WAIT_TICKS); } int ch = dma_index(c); memset(&dc[ch], 0, sizeof dc[ch]); dma_sts &= ~(0xFu << ((ch - 1) * 4)); cpu(CALL_COST); }
void dma_default_para_init(dma_init_type *s) { memset(s, 0, sizeof *s); }
void dma_init(dma_channel_type *c, dma_init_type *s) {
  int ch = dma_index(c); int req = dc[ch].req; dc[ch].dir = s->direction == DMA_DIR_MEMORY_TO_PERIPHERAL; dc[ch].loop = s->loop_mode_enable;
  dc[ch].mw = (int)s->memory_data_width; dc[ch].maddr = s->memory_base_addr; dc[ch].paddr = s->peripheral_base_addr;
  dc[ch].cnt = dc[ch].reload = s->buffer_size; dc[ch].idx = 0; dc[ch].req = req;
  if (s->memory_data_width != s->peripheral_data_width || !s->memory_inc_enable || s->peripheral_inc_enable) { printf("unexpected DMA widths/increments\n"); exit(2); }
  cpu(CALL_COST);
}
uint16_t adc_ordinary_conversion_data_get(adc_type *a) { cpu(CALL_COST); return ad.odt; }
void tmr_dma_request_enable(tmr_type *t, tmr_dma_request_type r, confirm_state s) { cpu(CALL_COST); if (s) tm.iden |= r; else tm.iden &= ~(uint32_t)r; }
static int stall_at = -1; static void maybe_stall(void) { if (stall_at >= 0 && stall_at-- == 0) cpu((uint64_t)(rand() % (int)(F_CPU / 1000000U * 90U))); }
uint32_t tmr_counter_value_get(tmr_type *t) { cpu(CALL_COST); maybe_stall(); return tm.cval; }
void tmr_counter_value_set(tmr_type *t, uint32_t v) { if (wait2) { wait2 = 0; cpu(WAIT_TICKS); } tm.cval = v; }
void tmr_flag_clear(tmr_type *t, uint32_t f) { cpu(CALL_COST); }
void dma_channel_enable(dma_channel_type *c, confirm_state s) { cpu(CALL_COST); dc[dma_index(c)].en = s; }
flag_status dma_flag_get(uint32_t f) { cpu(CALL_COST); return (dma_sts & f) ? SET : RESET; }
uint16_t dma_data_number_get(dma_channel_type *c) {
  cpu(CALL_COST); maybe_stall(); /* an interrupt of up to 90 us may land here */
  return (uint16_t)dc[dma_index(c)].cnt;
}

#define TASK() do { stall_at = (stall_prob && rand() % stall_prob == 0) ? rand() % 14 : -1; analog_task(); stall_at = -1; } while (0)
static int wrong_keys(void) {
  int bad = 0;
  for (int ch = 0; ch < (1 << ADC_NUM_MUX_SELECT_PINS); ch++)
    for (int in = 0; in < ADC_NUM_MUX_INPUTS; in++) {
      int key = mux_input_matrix[ch][in]; if (!key) continue;
      if (analog_read((uint8_t)(key - 1)) != 1000 + in * 10 + ch) bad++;
    }
  return bad;
}
static int connected_keys(void) { int n = 0; for (int ch = 0; ch < (1 << ADC_NUM_MUX_SELECT_PINS); ch++) for (int in = 0; in < ADC_NUM_MUX_INPUTS; in++) if (mux_input_matrix[ch][in]) n++; return n; }

int main(int argc, char **argv) {
  const char *mode = argc > 1 ? argv[1] : "run";
  srand(12345);
  uint64_t t_init0 = now;
  if (!strcmp(mode, "dead")) { /* the trigger never starts the ADC: the firmware must still come up */
    trigger_dead = 1; analog_init(); uint64_t t1 = now;
    for (int i = 0; i < 1000; i++) { cpu((uint64_t)(F_CPU / 1000000U) * LOOP_US); TASK(); }
    int zero = 1; for (int k = 0; k < NUM_KEYS; k++) if (analog_read((uint8_t)k)) zero = 0;
    printf("dead trigger: init returned after %.0f ms, scan running %d, timer stopped %d, all readings zero %d, analog_task costs %.2f us per pass\n",
           US(t1 - t_init0) / 1000, (int)scan_running, !tm.en, zero, US(now - t1) / 1000 - LOOP_US);
    return !(scan_running == 0 && !tm.en && zero);
  }
  analog_init();
  int bad0 = wrong_keys();
  printf("init: %.0f us, scan running %d, keys %d, wrong after init %d\n", US(now - t_init0), (int)scan_running, connected_keys(), bad0);
  printf("timing: step %u counts = %.3f us, scan %.2f us = %.0f scans/s; writes at", scan_period, US(scan_period), US(scan_period) * MUX_SCAN_LENGTH, 1e6 / (US(scan_period) * MUX_SCAN_LENGTH));
  for (uint32_t w = 0; w < num_writes; w++) printf(" %u (port %c)", write_count[w], 'A' + port_index(write_port[w]));
  printf("\n");

  /* fault-free run with a jittery main loop and interrupts landing inside analog_task */
  stall_prob = STALL_PROB;
  long passes = 0, bad_passes = 0; uint64_t r0 = scan_restarts;
  for (int i = 0; i < 20000; i++) { cpu((uint64_t)(F_CPU / 1000000U) * (LOOP_US / 2 + (unsigned)rand() % LOOP_US)); TASK(); passes++; if (wrong_keys()) bad_passes++; }
  printf("fault-free: %ld loop passes over %.0f ms, passes with a wrong key %ld, restarts %lu, samples %lu, spoiled samples %lu, triggers ignored %lu,\n"
         "            shortest settle before a sample %.3f us, measured step %.3f us\n",
         passes, US(now) / 1000, bad_passes, (unsigned long)(scan_restarts - r0), (unsigned long)n_samples, (unsigned long)n_spoiled, (unsigned long)n_trig_ignored,
         US(min_settle), US(t_last_trig - t_first_trig) / (double)(n_steps - 1));
  int fail = bad0 || bad_passes || scan_restarts != r0 || n_spoiled || n_trig_ignored || !scan_running;

  /* faults: lose one ADC trigger, then lose one select write; each must be found and repaired */
  for (int f = 0; f < 2; f++) {
    for (int rep = 0; rep < 200; rep++) {
      cpu((uint64_t)rand() % 5000);
      uint64_t rs = scan_restarts; long wrongp = 0, p = 0; uint64_t tf = now;
      if (f == 0) drop_trigger = (long)n_trig + 1 + rand() % 6; else drop_write = n_write_req + 1 + rand() % 6;
      int repaired = 0; uint64_t t_fix = 0;
      for (p = 0; p < 400; p++) {
        cpu((uint64_t)(F_CPU / 1000000U) * (LOOP_US / 2 + (unsigned)rand() % LOOP_US)); TASK();
        if (scan_restarts != rs && !repaired) { repaired = 1; t_fix = now; }
        if (wrong_keys()) wrongp++; else if (repaired) break;
      }
      static long worst_wrong[2], worst_us[2], not_found[2], done[2], sum_wrong[2];
      done[f]++; sum_wrong[f] += wrongp;
      if (!repaired || wrong_keys()) not_found[f]++;
      if (wrongp > worst_wrong[f]) worst_wrong[f] = wrongp;
      if (repaired && (long)US(t_fix - tf) > worst_us[f]) worst_us[f] = (long)US(t_fix - tf);
      if (rep == 199) {
        printf("fault %s: %ld trials, not repaired %ld, longest time to repair %ld us, loop passes that read a wrong key: mean %.1f, most %ld\n",
               f ? "lost select write" : "lost ADC trigger ", done[f], not_found[f], worst_us[f], (double)sum_wrong[f] / (double)done[f], worst_wrong[f]);
        if (not_found[f]) fail = 1;
      }
    }
  }
  /* and it must be clean again afterwards */
  long bad_after = 0; uint64_t r1 = scan_restarts; uint64_t sp = n_spoiled;
  for (int i = 0; i < 4000; i++) { cpu((uint64_t)(F_CPU / 1000000U) * (LOOP_US / 2 + (unsigned)rand() % LOOP_US)); TASK(); if (wrong_keys()) bad_after++; }
  printf("after the faults: passes with a wrong key %ld, further restarts %lu\n", bad_after, (unsigned long)(scan_restarts - r1));
  (void)sp;
  if (bad_after || scan_restarts != r1) fail = 1;
  printf(fail ? "RESULT: FAIL\n" : "RESULT: ok\n");
  return fail;
}
