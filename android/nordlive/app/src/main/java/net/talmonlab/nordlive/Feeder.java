package net.talmonlab.nordlive;

import android.os.ParcelFileDescriptor;
import java.io.IOException;
import java.io.OutputStream;

/** Plays a recording to one recognizer, through a pipe. */
class Feeder extends Thread {
  final ParcelFileDescriptor readEnd;
  private final ParcelFileDescriptor writeEnd;
  private final Sound sound;
  Feeder(Sound s) throws IOException { ParcelFileDescriptor[] p = ParcelFileDescriptor.createPipe(); readEnd = p[0]; writeEnd = p[1]; sound = s; }
  @Override public void run() {
    try (OutputStream out = new ParcelFileDescriptor.AutoCloseOutputStream(writeEnd)) { sound.playTo(out); }
    catch (IOException e) { /* the recognizer has gone */ }
  }
  void close() { interrupt(); try { readEnd.close(); } catch (IOException e) { /* closed already */ } }
}
