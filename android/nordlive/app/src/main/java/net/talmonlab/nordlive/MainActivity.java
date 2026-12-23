package net.talmonlab.nordlive;

import android.Manifest;
import android.app.Activity;
import android.annotation.SuppressLint;
import android.hardware.usb.UsbManager;
import android.media.AudioDeviceInfo;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.os.Build;
import android.os.ParcelFileDescriptor;
import java.io.IOException;
import java.io.OutputStream;
import android.content.pm.PackageManager;
import android.app.NotificationManager;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.provider.Settings;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import androidx.webkit.WebViewAssetLoader;
import java.util.ArrayList;
import org.json.JSONObject;

/** Nord Live: the talmonlab web app, full screen, screen always on; a copy inside the app is used when the site cannot load. */
public class MainActivity extends Activity {
  static final String SITE = "https://talmonlab.bgu.ac.il/demos/nordlive/";
  static final String LOCAL = "https://appassets.androidplatform.net/assets/www/index.html";
  WebView web;
  boolean usedLocal = false;
  PermissionRequest pending;
  android.webkit.ValueCallback<Uri[]> fileCb;

  @Override protected void onActivityResult(int code, int result, Intent data) {
    if (code == 8 && fileCb != null) { fileCb.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(result, data)); fileCb = null; }
    else super.onActivityResult(code, result, data);
  }

  @Override public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
    if (code == 9) {                                         // the microphone, for speaking to the Nord
      if (res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED) startListening(speechLang);
      else heardError("The microphone was not allowed. Allow it for this app.");
      return;
    }
    if (pending == null) return;
    boolean ok = true; for (int g : res) ok &= g == PackageManager.PERMISSION_GRANTED;
    if (ok) pending.grant(pending.getResources()); else pending.deny();
    pending = null;
  }

  @Override protected void onCreate(Bundle b) {
    super.onCreate(b);
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    web = new WebView(this);
    setContentView(web);
    immersive();

    WebSettings s = web.getSettings();
    s.setJavaScriptEnabled(true);
    s.setDomStorageEnabled(true);
    s.setDatabaseEnabled(true);
    s.setMediaPlaybackRequiresUserGesture(false);
    s.setTextZoom(100);

    final WebViewAssetLoader assets = new WebViewAssetLoader.Builder()
        .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this)).build();

    web.setWebViewClient(new WebViewClient() {
      @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
        return assets.shouldInterceptRequest(r.getUrl());
      }
      @Override public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
        if (r.isForMainFrame() && !usedLocal) { usedLocal = true; v.loadUrl(LOCAL); }
      }
    });
    web.setWebChromeClient(new WebChromeClient() {
      @Override public boolean onShowFileChooser(WebView v, android.webkit.ValueCallback<Uri[]> cb, FileChooserParams p) {
        if (fileCb != null) fileCb.onReceiveValue(null);       // a sound file for the FX pads
        fileCb = cb;
        try { startActivityForResult(p.createIntent(), 8); } catch (Exception e) { fileCb = null; return false; }
        return true;
      }
      @Override public void onPermissionRequest(final PermissionRequest r) {
        runOnUiThread(() -> {                               // Web MIDI, camera (theremin), microphone (blow)
          java.util.ArrayList<String> need = new java.util.ArrayList<>();
          for (String res : r.getResources()) {
            if (res.equals(PermissionRequest.RESOURCE_VIDEO_CAPTURE) && checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) need.add(Manifest.permission.CAMERA);
            if (res.equals(PermissionRequest.RESOURCE_AUDIO_CAPTURE) && checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) need.add(Manifest.permission.RECORD_AUDIO);
          }
          if (need.isEmpty()) { r.grant(r.getResources()); return; }
          pending = r; requestPermissions(need.toArray(new String[0]), 7);
        });
      }
    });
    web.addJavascriptInterface(new Bridge(), "NordLiveApp");
    if (b != null) web.restoreState(b); else web.loadUrl(SITE);
  }

  void immersive() {
    if (android.os.Build.VERSION.SDK_INT >= 30) {
      getWindow().setDecorFitsSystemWindows(false);
      WindowInsetsController c = getWindow().getInsetsController();
      if (c != null) {
        c.hide(WindowInsets.Type.statusBars() | WindowInsets.Type.navigationBars());
        c.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
      }
    } else {
      getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
          | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
          | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE);
    }
  }
  @Override public void onWindowFocusChanged(boolean f) { super.onWindowFocusChanged(f); if (f) immersive(); }
  @Override protected void onSaveInstanceState(Bundle o) { super.onSaveInstanceState(o); web.saveState(o); }
  @Override public void onBackPressed() { if (web.canGoBack()) web.goBack(); else super.onBackPressed(); }

  // ---- speech to text, by the phone's own recognizer; the page gets nordHeard(text, final) or nordHeardError(message) ----
  SpeechRecognizer speech;
  OwnMic ownMic;                                             // set while the app itself records for the recognizer
  boolean skipOwnMic;                                        // the recognizer refused our recording: next time let it use the microphone itself

  /** Something is on the USB port. Android may then listen to it (many MIDI cables count as sound cards) instead of the phone's microphone. */
  boolean usbAttached() {
    UsbManager u = getSystemService(UsbManager.class);
    if (u != null && !u.getDeviceList().isEmpty()) return true;
    for (AudioDeviceInfo d : getSystemService(AudioManager.class).getDevices(AudioManager.GET_DEVICES_INPUTS))
      if (d.getType() == AudioDeviceInfo.TYPE_USB_DEVICE || d.getType() == AudioDeviceInfo.TYPE_USB_HEADSET) return true;
    return false;
  }

  /** Records from the phone's built-in microphone into a pipe that the recognizer reads. Ends after a pause, or after 9 seconds. */
  class OwnMic extends Thread {
    static final int RATE = 16000;
    final ParcelFileDescriptor readEnd, writeEnd;
    final AudioRecord rec;
    volatile boolean on = true;
    volatile String using = "";
    @SuppressLint("MissingPermission") OwnMic() throws IOException {
      int size = Math.max(AudioRecord.getMinBufferSize(RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT), 6400);
      rec = new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, size * 2);
      if (rec.getState() != AudioRecord.STATE_INITIALIZED) { rec.release(); throw new IOException("microphone busy"); }
      for (AudioDeviceInfo d : getSystemService(AudioManager.class).getDevices(AudioManager.GET_DEVICES_INPUTS))
        if (d.getType() == AudioDeviceInfo.TYPE_BUILTIN_MIC) { rec.setPreferredDevice(d); break; }
      ParcelFileDescriptor[] p = ParcelFileDescriptor.createPipe(); readEnd = p[0]; writeEnd = p[1];
    }
    @Override public void run() {
      byte[] b = new byte[3200];                             // 0.1 second
      try (OutputStream out = new ParcelFileDescriptor.AutoCloseOutputStream(writeEnd)) {
        rec.startRecording();
        double floor = -1; int quiet = 0, loud = 0;
        for (int i = 0; on && i < 90; i++) {
          int n = rec.read(b, 0, b.length); if (n <= 0) break;
          out.write(b, 0, n);
          if (i == 2) { AudioDeviceInfo d = rec.getRoutedDevice(); using = d == null ? "?" : d.getType() == AudioDeviceInfo.TYPE_BUILTIN_MIC ? "phone" : String.valueOf(d.getProductName()); }
          double sum = 0; for (int k = 0; k + 1 < n; k += 2) { int v = (short) ((b[k] & 255) | (b[k + 1] << 8)); sum += v * v; }
          double rms = Math.sqrt(sum / Math.max(1, n / 2));
          if (i < 3) continue;                               // some phones start with silence
          floor = floor < 0 ? rms : Math.min(rms, floor * 1.02 + 1);           // how loud the room is without you
          if (rms > Math.max(250, floor * 2.5)) { loud++; quiet = 0; } else quiet++;
          if (loud >= 3 && quiet >= 12) break;               // you spoke, then 1.2 seconds of quiet
        }
      } catch (IOException e) { /* the recognizer closed its end: it has what it needs */ }
      try { rec.stop(); } catch (IllegalStateException e) { /* never started */ }
      rec.release();
    }
    void finish() { on = false; }
    void close() { on = false; try { readEnd.close(); } catch (IOException e) { /* closed already */ } }
  }
  void endOwnMic() { if (ownMic != null) { ownMic.close(); ownMic = null; } }
  String speechLang = "en-US";
  void js(String call) { web.evaluateJavascript(call, null); }
  void heardError(String m) { js("window.nordHeardError && nordHeardError(" + JSONObject.quote(m) + ")"); }
  void startListening(String lang) {
    speechLang = lang;
    if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
      requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 9); return;
    }
    if (!SpeechRecognizer.isRecognitionAvailable(this)) { heardError("This phone has no speech recognition. You can type."); return; }
    if (speech != null) speech.destroy();
    endOwnMic();
    boolean usb = usbAttached();
    if (usb && !skipOwnMic && Build.VERSION.SDK_INT >= 33) try { ownMic = new OwnMic(); } catch (Exception e) { ownMic = null; }
    speech = SpeechRecognizer.createSpeechRecognizer(this);
    speech.setRecognitionListener(new RecognitionListener() {
      void pass(Bundle b, boolean last) {
        ArrayList<String> r = b == null ? null : b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
        String t = r == null || r.isEmpty() ? "" : r.get(0);
        if (last || !t.isEmpty()) js("window.nordHeard && nordHeard(" + JSONObject.quote(t) + "," + last + ")");
      }
      @Override public void onResults(Bundle b) { endOwnMic(); pass(b, true); }
      @Override public void onPartialResults(Bundle b) { pass(b, false); }
      @Override public void onError(int e) {
        boolean nothing = e == SpeechRecognizer.ERROR_NO_MATCH || e == SpeechRecognizer.ERROR_SPEECH_TIMEOUT, net = e == SpeechRecognizer.ERROR_NETWORK || e == SpeechRecognizer.ERROR_NETWORK_TIMEOUT;
        if (usb) {                                           // with a cable in, say which microphone was used, and try the other way next time
          String m = ownMic != null ? ownMic.using : "chosen by Android"; boolean own = ownMic != null; endOwnMic();
          if (!net) {
            skipOwnMic = own;
            heardError((nothing ? "I heard nothing" : "Voice did not work") + " (" + e + ", microphone: " + m + "). Try once more.");
            return;
          }
        }
        heardError(nothing ? "I heard nothing."
            : e == SpeechRecognizer.ERROR_NETWORK || e == SpeechRecognizer.ERROR_NETWORK_TIMEOUT ? "Voice needs a connection. You can type."
            : "Voice did not work (" + e + "). You can type.");
      }
      @Override public void onReadyForSpeech(Bundle b) {}
      @Override public void onBeginningOfSpeech() {}
      @Override public void onRmsChanged(float v) {}
      @Override public void onBufferReceived(byte[] b) {}
      @Override public void onEndOfSpeech() {}
      @Override public void onEvent(int t, Bundle b) {}
    });
    Intent ask = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
        .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
        .putExtra(RecognizerIntent.EXTRA_LANGUAGE, lang)
        .putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
    if (ownMic != null) {
      ask.putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE, ownMic.readEnd)
          .putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_CHANNEL_COUNT, 1)
          .putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_ENCODING, AudioFormat.ENCODING_PCM_16BIT)
          .putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_SAMPLING_RATE, OwnMic.RATE);
      ownMic.start();
    }
    speech.startListening(ask);
  }
  @Override protected void onDestroy() { endOwnMic(); if (speech != null) speech.destroy(); super.onDestroy(); }

  /** Called from the page as window.NordLiveApp */
  class Bridge {
    @JavascriptInterface public void listen(String lang) { runOnUiThread(() -> startListening(lang)); }
    @JavascriptInterface public void stopListening() { runOnUiThread(() -> { if (ownMic != null) ownMic.finish(); else if (speech != null) speech.stopListening(); }); }
    @JavascriptInterface public boolean dndOn() {
      NotificationManager n = getSystemService(NotificationManager.class);
      return n.getCurrentInterruptionFilter() != NotificationManager.INTERRUPTION_FILTER_ALL;
    }
    @JavascriptInterface public void setDnd(boolean on) {
      NotificationManager n = getSystemService(NotificationManager.class);
      if (!n.isNotificationPolicyAccessGranted()) {          // first time: Android asks the user to allow it
        startActivity(new Intent(Settings.ACTION_NOTIFICATION_POLICY_ACCESS_SETTINGS));
        return;
      }
      n.setInterruptionFilter(on ? NotificationManager.INTERRUPTION_FILTER_ALARMS : NotificationManager.INTERRUPTION_FILTER_ALL);
    }
    @JavascriptInterface public void flightSettings() {
      startActivity(new Intent(Settings.ACTION_AIRPLANE_MODE_SETTINGS));
    }
    @JavascriptInterface public String version() { return BuildConfig.VERSION_NAME; }
    @JavascriptInterface public int versionCode() { return BuildConfig.VERSION_CODE; }
    @JavascriptInterface public void openUrl(String url) {            // e.g. the new APK: the browser downloads it
      startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
    }
    @JavascriptInterface public void appSettings() {                  // to allow the microphone or camera by hand
      startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName())));
    }
  }
}
