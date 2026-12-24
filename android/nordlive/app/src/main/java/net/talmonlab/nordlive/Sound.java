package net.talmonlab.nordlive;

import java.io.IOException;
import java.io.OutputStream;

/** A recording (16 kHz, mono, 16 bit) that grows while others already read it, and that can be read again from the start. */
class Sound {
  static final int RATE = 16000, STEP = 3200;                // STEP: 0.1 second, in bytes
  private final byte[] all = new byte[STEP * 100];
  private int size = 0;
  private boolean done = false;
  synchronized void add(byte[] b, int n) { n = Math.min(n, all.length - size); System.arraycopy(b, 0, all, size, n); size += n; notifyAll(); }
  synchronized void end() { done = true; notifyAll(); }
  synchronized boolean ended() { return done; }
  /** Copies what comes after position at into b, waiting for it if needed; -1 at the end. */
  synchronized int read(int at, byte[] b) throws InterruptedException {
    while (at >= size && !done) wait();
    int n = Math.min(b.length, size - at); if (n <= 0) return -1;
    System.arraycopy(all, at, b, 0, n); return n;
  }
  /** Everything from the start, live, and then a second and a half of silence, so the recognizer knows the sentence is over. */
  void playTo(OutputStream out) throws IOException {
    byte[] b = new byte[STEP];
    try {
      for (int at = 0, n; (n = read(at, b)) > 0; at += n) out.write(b, 0, n);
      byte[] quiet = new byte[STEP]; for (int i = 0; i < 15; i++) out.write(quiet);
      out.flush();
    } catch (InterruptedException e) { /* closed */ }
  }
}
