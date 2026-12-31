package com.firestick.dashboard;

import android.app.Activity;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.os.Bundle;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.util.Base64;

import com.google.zxing.BarcodeFormat;
import com.google.zxing.EncodeHintType;
import com.google.zxing.MultiFormatWriter;
import com.google.zxing.common.BitMatrix;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.NetworkInterface;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URL;
import java.net.URLDecoder;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.DayOfWeek;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.ZoneOffset;
import java.time.ZonedDateTime;
import java.time.format.DateTimeFormatter;
import java.time.temporal.ChronoUnit;
import java.time.temporal.TemporalAdjusters;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.Enumeration;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends Activity {
    private static final int SETUP_PORT = 8787;
    private static final String PREFS = "fire_stick_dashboard";
    private static final String KEY_CALENDAR_URL = "calendar_url";
    private static final String KEY_CITY = "weather_city";
    private static final String KEY_EVENTS_CACHE = "calendar_events_cache";
    private static final String KEY_EVENTS_CACHE_TIME = "calendar_events_cache_time";

    private WebView webView;
    private LocalSetupServer setupServer;
    private String setupToken = UUID.randomUUID().toString().replace("-", "");

    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        applyImmersiveMode();

        webView = new WebView(this);
        webView.setBackgroundColor(Color.rgb(10, 14, 23));
        webView.setFocusable(true);
        webView.setFocusableInTouchMode(true);

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(true);
        settings.setAllowContentAccess(true);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        settings.setMediaPlaybackRequiresUserGesture(true);
        settings.setDefaultTextEncodingName("UTF-8");

        webView.setWebViewClient(new WebViewClient());
        webView.setWebChromeClient(new WebChromeClient());
        webView.addJavascriptInterface(new DashboardBridge(), "AndroidDashboard");
        setContentView(webView);

        setupServer = new LocalSetupServer();
        setupServer.start();
        webView.loadUrl("file:///android_asset/dashboard.html");
    }

    @Override
    protected void onResume() {
        super.onResume();
        applyImmersiveMode();
    }

    @Override
    protected void onDestroy() {
        if (setupServer != null) setupServer.stopServer();
        if (webView != null) {
            webView.removeJavascriptInterface("AndroidDashboard");
            webView.destroy();
        }
        super.onDestroy();
    }

    private void applyImmersiveMode() {
        getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                | View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
        );
    }

    private android.content.SharedPreferences prefs() {
        return getSharedPreferences(PREFS, MODE_PRIVATE);
    }

    private final class DashboardBridge {
        @JavascriptInterface
        public String getSettingsJson() {
            try {
                JSONObject settings = new JSONObject();
                settings.put("city", prefs().getString(KEY_CITY, "Portland, OR"));
                settings.put("calendarConfigured", !prefs().getString(KEY_CALENDAR_URL, "").isEmpty());
                settings.put("setupUrl", getSetupUrl());
                return settings.toString();
            } catch (Exception ignored) {
                return "{\"city\":\"Portland, OR\",\"calendarConfigured\":false}";
            }
        }

        @JavascriptInterface
        public String getCalendarEvents() {
            return loadCalendarEvents();
        }

        @JavascriptInterface
        public String getSetupUrl() {
            return MainActivity.this.getSetupUrl();
        }

        @JavascriptInterface
        public String getSetupQrDataUrl() {
            return createQrDataUrl(getSetupUrl());
        }

        @JavascriptInterface
        public void clearCalendar() {
            prefs().edit()
                .remove(KEY_CALENDAR_URL)
                .remove(KEY_EVENTS_CACHE)
                .remove(KEY_EVENTS_CACHE_TIME)
                .apply();
        }
    }

    private String getSetupUrl() {
        String ip = findLocalIpv4();
        if (ip == null) return "";
        return "http://" + ip + ":" + SETUP_PORT + "/?key=" + setupToken;
    }

    private String createQrDataUrl(String value) {
        if (value == null || value.isEmpty()) return "";
        try {
            Map<EncodeHintType, Object> hints = new HashMap<>();
            hints.put(EncodeHintType.MARGIN, 1);
            BitMatrix matrix = new MultiFormatWriter().encode(value, BarcodeFormat.QR_CODE, 360, 360, hints);
            Bitmap bitmap = Bitmap.createBitmap(360, 360, Bitmap.Config.ARGB_8888);
            for (int x = 0; x < 360; x++) {
                for (int y = 0; y < 360; y++) {
                    bitmap.setPixel(x, y, matrix.get(x, y) ? Color.BLACK : Color.WHITE);
                }
            }
            ByteArrayOutputStream output = new ByteArrayOutputStream();
            bitmap.compress(Bitmap.CompressFormat.PNG, 100, output);
            bitmap.recycle();
            return "data:image/png;base64," + Base64.encodeToString(output.toByteArray(), Base64.NO_WRAP);
        } catch (Exception error) {
            return "";
        }
    }

    private String findLocalIpv4() {
        try {
            Enumeration<NetworkInterface> interfaces = NetworkInterface.getNetworkInterfaces();
            List<String> candidates = new ArrayList<>();
            while (interfaces.hasMoreElements()) {
                NetworkInterface network = interfaces.nextElement();
                if (!network.isUp() || network.isLoopback()) continue;
                Enumeration<InetAddress> addresses = network.getInetAddresses();
                while (addresses.hasMoreElements()) {
                    InetAddress address = addresses.nextElement();
                    if (address instanceof Inet4Address && !address.isLoopbackAddress() && address.isSiteLocalAddress()) {
                        candidates.add(address.getHostAddress());
                    }
                }
            }
            Collections.sort(candidates);
            return candidates.isEmpty() ? null : candidates.get(0);
        } catch (Exception ignored) {
            return null;
        }
    }

    private String loadCalendarEvents() {
        String calendarUrl = prefs().getString(KEY_CALENDAR_URL, "");
        if (calendarUrl.isEmpty()) {
            JSONObject result = new JSONObject();
            try {
                result.put("configured", false);
                result.put("events", new JSONArray());
            } catch (Exception ignored) {}
            return result.toString();
        }

        long now = System.currentTimeMillis();
        long cachedAt = prefs().getLong(KEY_EVENTS_CACHE_TIME, 0L);
        String cached = prefs().getString(KEY_EVENTS_CACHE, "");
        if (!cached.isEmpty() && now - cachedAt < 5 * 60 * 1000L) return cached;

        try {
            String ics = downloadCalendar(calendarUrl);
            JSONArray events = parseCalendar(ics);
            JSONObject result = new JSONObject();
            result.put("configured", true);
            result.put("events", events);
            result.put("updatedAt", now);
            String json = result.toString();
            prefs().edit().putString(KEY_EVENTS_CACHE, json).putLong(KEY_EVENTS_CACHE_TIME, now).apply();
            return json;
        } catch (Exception error) {
            if (!cached.isEmpty()) {
                try {
                    JSONObject old = new JSONObject(cached);
                    old.put("stale", true);
                    old.put("error", "Calendar refresh failed; showing the last saved agenda.");
                    return old.toString();
                } catch (Exception ignored) {}
            }
            JSONObject result = new JSONObject();
            try {
                result.put("configured", true);
                result.put("events", new JSONArray());
                result.put("error", "Calendar could not be reached. Check the subscription URL and internet connection.");
            } catch (Exception ignored) {}
            return result.toString();
        }
    }

    private String downloadCalendar(String address) throws Exception {
        URL url = new URL(address);
        HttpURLConnection connection = (HttpURLConnection) url.openConnection();
        connection.setRequestMethod("GET");
        connection.setConnectTimeout(10000);
        connection.setReadTimeout(15000);
        connection.setInstanceFollowRedirects(true);
        connection.setRequestProperty("User-Agent", "FireStickDashboard/1.0");
        connection.setRequestProperty("Accept", "text/calendar,text/plain,*/*");
        try {
            int status = connection.getResponseCode();
            if (status < 200 || status >= 300) throw new IllegalStateException("Calendar server returned HTTP " + status);
            try (InputStream input = connection.getInputStream()) {
                ByteArrayOutputStream output = new ByteArrayOutputStream();
                byte[] buffer = new byte[8192];
                int count;
                int total = 0;
                while ((count = input.read(buffer)) != -1) {
                    total += count;
                    if (total > 2_000_000) throw new IllegalStateException("Calendar feed is larger than 2 MB");
                    output.write(buffer, 0, count);
                }
                return output.toString(StandardCharsets.UTF_8.name());
            }
        } finally {
            connection.disconnect();
        }
    }

    private static final class IcsProperty {
        final String value;
        final Map<String, String> parameters;

        IcsProperty(String value, Map<String, String> parameters) {
            this.value = value;
            this.parameters = parameters;
        }
    }

    private JSONArray parseCalendar(String source) throws Exception {
        String unfolded = source.replace("\r\n ", "").replace("\n ", "").replace("\r\n\t", "").replace("\n\t", "");
        String[] lines = unfolded.split("\\r?\\n");
        List<Map<String, IcsProperty>> rawEvents = new ArrayList<>();
        Map<String, IcsProperty> current = null;

        for (String line : lines) {
            String trimmed = line.trim();
            if (trimmed.equalsIgnoreCase("BEGIN:VEVENT")) {
                current = new LinkedHashMap<>();
            } else if (trimmed.equalsIgnoreCase("END:VEVENT")) {
                if (current != null) rawEvents.add(current);
                current = null;
            } else if (current != null) {
                int colon = line.indexOf(':');
                if (colon <= 0) continue;
                String[] left = line.substring(0, colon).split(";");
                String name = left[0].toUpperCase(Locale.US);
                Map<String, String> parameters = new HashMap<>();
                for (int i = 1; i < left.length; i++) {
                    int equals = left[i].indexOf('=');
                    if (equals > 0) parameters.put(left[i].substring(0, equals).toUpperCase(Locale.US), left[i].substring(equals + 1).replace("\"", ""));
                }
                current.put(name, new IcsProperty(line.substring(colon + 1), parameters));
            }
        }

        ZonedDateTime now = ZonedDateTime.now();
        ZonedDateTime cutoff = now.plusDays(8);
        List<JSONObject> expanded = new ArrayList<>();

        for (Map<String, IcsProperty> event : rawEvents) {
            IcsProperty status = event.get("STATUS");
            if (status != null && status.value.equalsIgnoreCase("CANCELLED")) continue;
            IcsProperty startProperty = event.get("DTSTART");
            if (startProperty == null) continue;

            ZonedDateTime start = parseIcsDate(startProperty);
            IcsProperty endProperty = event.get("DTEND");
            ZonedDateTime end = endProperty == null ? start.plusHours(1) : parseIcsDate(endProperty);
            Duration duration = Duration.between(start, end);
            if (duration.isNegative() || duration.isZero()) duration = Duration.ofHours(1);

            IcsProperty summaryProperty = event.get("SUMMARY");
            IcsProperty locationProperty = event.get("LOCATION");
            IcsProperty ruleProperty = event.get("RRULE");
            String summary = summaryProperty == null ? "(No title)" : unescapeIcs(summaryProperty.value);
            String location = locationProperty == null ? "" : unescapeIcs(locationProperty.value);
            String rule = ruleProperty == null ? "" : ruleProperty.value;

            List<ZonedDateTime> starts = expandOccurrences(start, rule, now.minusHours(2), cutoff);
            for (ZonedDateTime occurrence : starts) {
                ZonedDateTime occurrenceEnd = occurrence.plus(duration);
                JSONObject item = new JSONObject();
                item.put("title", summary);
                item.put("location", location);
                item.put("start", occurrence.toInstant().toString());
                item.put("end", occurrenceEnd.toInstant().toString());
                item.put("allDay", "DATE".equalsIgnoreCase(startProperty.parameters.get("VALUE")) || startProperty.value.length() == 8);
                expanded.add(item);
            }
        }

        Collections.sort(expanded, new Comparator<JSONObject>() {
            @Override
            public int compare(JSONObject first, JSONObject second) {
                return Long.compare(parseJsonTime(first.optString("start")), parseJsonTime(second.optString("start")));
            }
        });
        JSONArray result = new JSONArray();
        for (int i = 0; i < Math.min(expanded.size(), 40); i++) result.put(expanded.get(i));
        return result;
    }

    private long parseJsonTime(String value) {
        try { return Instant.parse(value).toEpochMilli(); } catch (Exception ignored) { return Long.MAX_VALUE; }
    }

    private ZonedDateTime parseIcsDate(IcsProperty property) {
        String value = property.value.trim();
        String tzid = property.parameters.get("TZID");
        ZoneId zone = ZoneId.systemDefault();
        if (tzid != null) {
            try { zone = ZoneId.of(tzid); } catch (Exception ignored) {}
        }
        if (value.length() == 8) {
            LocalDate date = LocalDate.parse(value, DateTimeFormatter.BASIC_ISO_DATE);
            return date.atStartOfDay(zone);
        }
        DateTimeFormatter dateTimeFormat = DateTimeFormatter.ofPattern("uuuuMMdd'T'HHmmss", Locale.US);
        String normalized = value.endsWith("Z") ? value.substring(0, value.length() - 1) : value;
        LocalDateTime local = LocalDateTime.parse(normalized, dateTimeFormat);
        if (value.endsWith("Z")) return local.toInstant(ZoneOffset.UTC).atZone(zone);
        return local.atZone(zone);
    }

    private List<ZonedDateTime> expandOccurrences(ZonedDateTime start, String rule, ZonedDateTime from, ZonedDateTime to) {
        List<ZonedDateTime> result = new ArrayList<>();
        if (rule == null || rule.isEmpty()) {
            if (!start.isBefore(from) && !start.isAfter(to)) result.add(start);
            return result;
        }

        Map<String, String> values = new HashMap<>();
        for (String piece : rule.split(";")) {
            int equals = piece.indexOf('=');
            if (equals > 0) values.put(piece.substring(0, equals).toUpperCase(Locale.US), piece.substring(equals + 1));
        }
        String frequency = values.containsKey("FREQ") ? values.get("FREQ") : "";
        int interval = parsePositiveInt(values.get("INTERVAL"), 1);
        int countLimit = parsePositiveInt(values.get("COUNT"), 1000);
        ZonedDateTime until = null;
        if (values.containsKey("UNTIL")) {
            try { until = parseIcsDate(new IcsProperty(values.get("UNTIL"), Collections.emptyMap())); } catch (Exception ignored) {}
        }

        List<DayOfWeek> byDays = new ArrayList<>();
        if (values.containsKey("BYDAY")) {
            for (String day : values.get("BYDAY").split(",")) {
                String code = day.length() >= 2 ? day.substring(day.length() - 2) : day;
                DayOfWeek parsed = dayOfWeek(code);
                if (parsed != null) byDays.add(parsed);
            }
        }

        int generated = 0;
        for (int index = 0; index < 370; index++) {
            ZonedDateTime candidate;
            boolean match;
            switch (frequency) {
                case "DAILY":
                    candidate = start.plusDays(index);
                    match = index % interval == 0 && (byDays.isEmpty() || byDays.contains(candidate.getDayOfWeek()));
                    break;
                case "WEEKLY":
                    candidate = start.plusDays(index);
                    LocalDate firstWeek = start.toLocalDate().with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY));
                    long week = ChronoUnit.WEEKS.between(firstWeek, candidate.toLocalDate().with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY)));
                    List<DayOfWeek> weeklyDays = byDays.isEmpty() ? Collections.singletonList(start.getDayOfWeek()) : byDays;
                    match = week >= 0 && week % interval == 0 && weeklyDays.contains(candidate.getDayOfWeek()) && !candidate.isBefore(start);
                    break;
                case "MONTHLY":
                    candidate = start.plusMonths(index);
                    match = index % interval == 0 && candidate.getDayOfMonth() == start.getDayOfMonth();
                    break;
                case "YEARLY":
                    candidate = start.plusYears(index);
                    match = index % interval == 0;
                    break;
                default:
                    candidate = start;
                    match = index == 0;
                    break;
            }
            if (candidate.isAfter(to) || (until != null && candidate.isAfter(until))) break;
            if (!match) continue;
            generated++;
            if (generated > countLimit) break;
            if (!candidate.isBefore(from)) result.add(candidate);
            if (frequency.isEmpty()) break;
        }
        return result;
    }

    private int parsePositiveInt(String value, int fallback) {
        try { int parsed = Integer.parseInt(value); return parsed > 0 ? parsed : fallback; }
        catch (Exception ignored) { return fallback; }
    }

    private DayOfWeek dayOfWeek(String code) {
        switch (code.toUpperCase(Locale.US)) {
            case "MO": return DayOfWeek.MONDAY;
            case "TU": return DayOfWeek.TUESDAY;
            case "WE": return DayOfWeek.WEDNESDAY;
            case "TH": return DayOfWeek.THURSDAY;
            case "FR": return DayOfWeek.FRIDAY;
            case "SA": return DayOfWeek.SATURDAY;
            case "SU": return DayOfWeek.SUNDAY;
            default: return null;
        }
    }

    private String unescapeIcs(String value) {
        return value.replace("\\n", "\n").replace("\\N", "\n").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\");
    }

    private final class LocalSetupServer extends Thread {
        private volatile boolean running = true;
        private ServerSocket serverSocket;

        LocalSetupServer() {
            super("FireStickDashboard-SetupServer");
            setDaemon(true);
        }

        @Override
        public void run() {
            try {
                serverSocket = new ServerSocket(SETUP_PORT, 12, InetAddress.getByName("0.0.0.0"));
                while (running) {
                    Socket client = serverSocket.accept();
                    Thread worker = new Thread(() -> handleClient(client), "Dashboard-Setup-Request");
                    worker.setDaemon(true);
                    worker.start();
                }
            } catch (Exception error) {
                android.util.Log.w("FireStickDashboard", "Setup server stopped", error);
            } finally {
                running = false;
                closeQuietly(serverSocket);
            }
        }

        void stopServer() {
            running = false;
            closeQuietly(serverSocket);
        }

        private void handleClient(Socket client) {
            try (Socket socket = client) {
                socket.setSoTimeout(7000);
                InputStream input = new BufferedInputStream(socket.getInputStream());
                String requestLine = readHttpLine(input);
                if (requestLine == null || requestLine.isEmpty()) return;
                String[] parts = requestLine.split(" ");
                if (parts.length < 2) return;
                String method = parts[0].toUpperCase(Locale.US);
                String target = parts[1];

                int contentLength = 0;
                String header;
                while ((header = readHttpLine(input)) != null && !header.isEmpty()) {
                    int colon = header.indexOf(':');
                    if (colon > 0 && header.substring(0, colon).equalsIgnoreCase("Content-Length")) {
                        contentLength = Math.min(32768, Integer.parseInt(header.substring(colon + 1).trim()));
                    }
                }
                byte[] bodyBytes = readExactly(input, contentLength);
                String body = new String(bodyBytes, StandardCharsets.UTF_8);
                String path = target.split("\\?", 2)[0];
                Map<String, String> query = parseForm(target.contains("?") ? target.substring(target.indexOf('?') + 1) : "");

                if (!setupToken.equals(query.get("key"))) {
                    sendResponse(socket.getOutputStream(), 403, "text/plain; charset=utf-8", "This setup link is no longer valid.");
                    return;
                }

                if ("GET".equals(method) && "/".equals(path)) {
                    String html = readAsset("setup.html");
                    sendResponse(socket.getOutputStream(), 200, "text/html; charset=utf-8", html);
                    return;
                }

                if ("POST".equals(method) && "/save".equals(path)) {
                    Map<String, String> form = parseForm(body);
                    String calendarUrl = form.getOrDefault("calendarUrl", "").trim();
                    String city = form.getOrDefault("city", "Portland, OR").trim();
                    if (city.isEmpty() || city.length() > 80) {
                        sendResponse(socket.getOutputStream(), 400, "application/json; charset=utf-8", "{\"ok\":false,\"error\":\"Enter a city or ZIP code.\"}");
                        return;
                    }
                    if (!calendarUrl.isEmpty() && !isGoogleIcalUrl(calendarUrl)) {
                        sendResponse(socket.getOutputStream(), 400, "application/json; charset=utf-8", "{\"ok\":false,\"error\":\"Use the Google Calendar Secret address in iCal format (an HTTPS calendar.google.com URL ending in .ics).\"}");
                        return;
                    }
                    prefs().edit().putString(KEY_CITY, city).putString(KEY_CALENDAR_URL, calendarUrl)
                        .remove(KEY_EVENTS_CACHE).remove(KEY_EVENTS_CACHE_TIME).apply();
                    sendResponse(socket.getOutputStream(), 200, "application/json; charset=utf-8", "{\"ok\":true}");
                    runOnUiThread(() -> {
                        if (webView != null) webView.evaluateJavascript("refreshDashboard()", null);
                    });
                    return;
                }

                if ("POST".equals(method) && "/clear".equals(path)) {
                    prefs().edit().remove(KEY_CALENDAR_URL).remove(KEY_EVENTS_CACHE).remove(KEY_EVENTS_CACHE_TIME).apply();
                    sendResponse(socket.getOutputStream(), 200, "application/json; charset=utf-8", "{\"ok\":true}");
                    return;
                }

                sendResponse(socket.getOutputStream(), 404, "text/plain; charset=utf-8", "Not found.");
            } catch (Exception error) {
                android.util.Log.w("FireStickDashboard", "Setup request failed", error);
            }
        }

        private boolean isGoogleIcalUrl(String value) {
            try {
                URL url = new URL(value);
                return "https".equalsIgnoreCase(url.getProtocol())
                    && "calendar.google.com".equalsIgnoreCase(url.getHost())
                    && url.getPath().contains("/calendar/ical/")
                    && url.getPath().endsWith(".ics");
            } catch (Exception ignored) {
                return false;
            }
        }

        private Map<String, String> parseForm(String text) throws Exception {
            Map<String, String> result = new HashMap<>();
            for (String item : text.split("&")) {
                if (item.isEmpty()) continue;
                String[] pair = item.split("=", 2);
                String key = URLDecoder.decode(pair[0], "UTF-8");
                String value = pair.length > 1 ? URLDecoder.decode(pair[1], "UTF-8") : "";
                result.put(key, value);
            }
            return result;
        }

        private String readAsset(String name) throws Exception {
            try (InputStream stream = getAssets().open(name)) {
                ByteArrayOutputStream output = new ByteArrayOutputStream();
                byte[] buffer = new byte[4096];
                int count;
                while ((count = stream.read(buffer)) != -1) output.write(buffer, 0, count);
                return output.toString(StandardCharsets.UTF_8.name());
            }
        }

        private String readHttpLine(InputStream input) throws Exception {
            ByteArrayOutputStream output = new ByteArrayOutputStream();
            int value;
            while ((value = input.read()) != -1) {
                if (value == '\n') break;
                if (value != '\r') output.write(value);
                if (output.size() > 8192) throw new IllegalStateException("HTTP header line too long");
            }
            if (value == -1 && output.size() == 0) return null;
            return output.toString(StandardCharsets.UTF_8.name());
        }

        private byte[] readExactly(InputStream input, int length) throws Exception {
            byte[] result = new byte[length];
            int offset = 0;
            while (offset < length) {
                int read = input.read(result, offset, length - offset);
                if (read < 0) break;
                offset += read;
            }
            if (offset == length) return result;
            byte[] shorter = new byte[offset];
            System.arraycopy(result, 0, shorter, 0, offset);
            return shorter;
        }

        private void sendResponse(OutputStream raw, int status, String contentType, String text) throws Exception {
            byte[] bytes = text.getBytes(StandardCharsets.UTF_8);
            String reason = status == 200 ? "OK" : status == 403 ? "Forbidden" : status == 400 ? "Bad Request" : "Not Found";
            String header = "HTTP/1.1 " + status + " " + reason + "\r\n"
                + "Content-Type: " + contentType + "\r\n"
                + "Content-Length: " + bytes.length + "\r\n"
                + "Cache-Control: no-store\r\n"
                + "Connection: close\r\n\r\n";
            OutputStream output = new BufferedOutputStream(raw);
            output.write(header.getBytes(StandardCharsets.UTF_8));
            output.write(bytes);
            output.flush();
        }

        private void closeQuietly(java.io.Closeable closeable) {
            if (closeable != null) try { closeable.close(); } catch (Exception ignored) {}
        }
    }

    private static void closeQuietly(java.io.Closeable closeable) {
        if (closeable != null) try { closeable.close(); } catch (Exception ignored) {}
    }
}
