package net.talmonlab.nordlive;

/** Tells when you have spoken and then stopped, in a quiet or a noisy room. */
class Pause {
  private double floor = -1;                                 // how loud the room is without you
  private int step = 0, quiet = 0, loud = 0;
  boolean after(byte[] b, int n) {
    double sum = 0; for (int k = 0; k + 1 < n; k += 2) { int v = (short) ((b[k] & 255) | (b[k + 1] << 8)); sum += v * v; }
    return after(Math.sqrt(sum / Math.max(1, n / 2)));
  }
  boolean after(double rms) {
    if (step++ < 3) return false;                            // some phones start with silence
    floor = floor < 0 ? rms : Math.min(rms, floor * 1.02 + 1);
    if (rms > Math.max(250, floor * 2.5)) { loud++; quiet = 0; } else quiet++;
    return loud >= 3 && quiet >= 12;                         // 1.2 seconds of quiet
  }
}
