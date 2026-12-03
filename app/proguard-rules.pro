# Called from Python (Chaquopy) by name - keep it.
-keep class com.optiondesk.app.scanner.ScanLogListener { *; }
-keep class * implements com.optiondesk.app.scanner.ScanLogListener { *; }

# Credential Manager / Sign in with Google
-if class androidx.credentials.CredentialManager
-keep class androidx.credentials.playservices.** { *; }

# Strip verbose logging from release builds
-assumenosideeffects class android.util.Log {
    public static int v(...);
    public static int d(...);
    public static int i(...);
}
