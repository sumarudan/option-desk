package com.optiondesk.app.security

import android.content.Context
import android.content.SharedPreferences
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyStore
import java.security.MessageDigest
import java.security.SecureRandom
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.Mac
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.SecretKeySpec

/**
 * AES-256-GCM with a key that lives in the Android Keystore (hardware-backed where the phone
 * supports it). The key never leaves the Keystore, so the stored data is useless if copied off
 * the phone.
 */
object KeystoreCipher {
    private const val ALIAS = "optiondesk_master_key_v1"
    private const val TRANSFORMATION = "AES/GCM/NoPadding"
    private val lock = Any()

    private fun key(): SecretKey {
        synchronized(lock) {
            val ks = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
            (ks.getEntry(ALIAS, null) as? KeyStore.SecretKeyEntry)?.let { return it.secretKey }
            return newKey()
        }
    }

    private fun newKey(): SecretKey {
        val gen = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        gen.init(
            KeyGenParameterSpec.Builder(ALIAS, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .build()
        )
        return gen.generateKey()
    }

    fun encrypt(plain: ByteArray, aad: ByteArray): String {
        val c = Cipher.getInstance(TRANSFORMATION)
        c.init(Cipher.ENCRYPT_MODE, key())
        c.updateAAD(aad)
        val ct = c.doFinal(plain)
        return b64(c.iv) + ":" + b64(ct)
    }

    fun decrypt(text: String, aad: ByteArray): ByteArray? = runCatching {
        val parts = text.split(":")
        require(parts.size == 2)
        val c = Cipher.getInstance(TRANSFORMATION)
        c.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, unb64(parts[0])))
        c.updateAAD(aad)
        c.doFinal(unb64(parts[1]))
    }.getOrNull()

    private fun b64(b: ByteArray) = Base64.encodeToString(b, Base64.NO_WRAP)
    private fun unb64(s: String) = Base64.decode(s, Base64.NO_WRAP)
}

/** SharedPreferences where every value is encrypted with [KeystoreCipher] (key name = AAD). */
class SecurePrefs(context: Context, name: String) {
    private val prefs: SharedPreferences = context.getSharedPreferences(name, Context.MODE_PRIVATE)

    fun getString(key: String): String? =
        prefs.getString(key, null)?.let { KeystoreCipher.decrypt(it, key.toByteArray())?.toString(Charsets.UTF_8) }

    /** Synchronous write (commit) - used for users / credentials so nothing is lost on a crash. */
    fun putString(key: String, value: String?) {
        val e = prefs.edit()
        if (value == null) e.remove(key) else e.putString(key, KeystoreCipher.encrypt(value.toByteArray(), key.toByteArray()))
        e.commit()
    }

    /** Several values in one encrypted commit. */
    fun putAll(values: Map<String, String?>) {
        val e = prefs.edit()
        values.forEach { (k, v) ->
            if (v == null) e.remove(k) else e.putString(k, KeystoreCipher.encrypt(v.toByteArray(), k.toByteArray()))
        }
        e.commit()
    }

    fun getBoolean(key: String, def: Boolean) = getString(key)?.toBooleanStrictOrNull() ?: def
    fun putBoolean(key: String, v: Boolean) = putString(key, v.toString())
    fun getInt(key: String, def: Int) = getString(key)?.toIntOrNull() ?: def
    fun putInt(key: String, v: Int) = putString(key, v.toString())
    fun getLong(key: String, def: Long) = getString(key)?.toLongOrNull() ?: def
    fun putLong(key: String, v: Long) = putString(key, v.toString())
    fun getDouble(key: String, def: Double) = getString(key)?.toDoubleOrNull() ?: def
    fun putDouble(key: String, v: Double) = putString(key, v.toString())
    fun clear() { prefs.edit().clear().commit() }
}

/**
 * PBKDF2-HMAC-SHA256 (RFC 8018) implemented on top of HmacSHA256 so it behaves identically on
 * every Android version (the platform "PBKDF2WithHmacSHA256" factory only exists from API 26).
 * Format:  pbkdf2-sha256$<iterations>$<salt b64>$<hash b64>
 */
object PasswordHasher {
    private const val ITERATIONS = 120_000
    private const val SALT_BYTES = 16

    fun hash(password: String): String {
        val salt = ByteArray(SALT_BYTES).also { SecureRandom().nextBytes(it) }
        val dk = pbkdf2(password.toByteArray(Charsets.UTF_8), salt, ITERATIONS)
        return "pbkdf2-sha256\$$ITERATIONS\$${enc(salt)}\$${enc(dk)}"
    }

    fun verify(password: String, stored: String): Boolean {
        val p = stored.split("$")
        if (p.size != 4 || p[0] != "pbkdf2-sha256" || password.isEmpty()) return false
        val iter = p[1].toIntOrNull() ?: return false
        val dk = pbkdf2(password.toByteArray(Charsets.UTF_8), dec(p[2]), iter)
        return MessageDigest.isEqual(dk, dec(p[3]))           // constant-time compare
    }

    private fun pbkdf2(password: ByteArray, salt: ByteArray, iterations: Int): ByteArray {
        val mac = Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(if (password.isEmpty()) byteArrayOf(0) else password, "HmacSHA256"))
        mac.update(salt)
        mac.update(byteArrayOf(0, 0, 0, 1))
        var u = mac.doFinal()
        val out = u.copyOf()
        repeat(iterations - 1) {
            u = mac.doFinal(u)
            for (i in out.indices) out[i] = (out[i].toInt() xor u[i].toInt()).toByte()
        }
        return out
    }

    private fun enc(b: ByteArray) = Base64.encodeToString(b, Base64.NO_WRAP)
    private fun dec(s: String) = Base64.decode(s, Base64.NO_WRAP)
}

object PasswordPolicy {
    const val RULES = "At least 8 characters with an upper-case letter, a lower-case letter, a digit and a symbol."

    /** null = OK, else the reason it is rejected. */
    fun check(password: String, username: String? = null): String? = when {
        password.length < 8 -> "Password must be at least 8 characters."
        password.length > 64 -> "Password must be at most 64 characters."
        password.none { it.isUpperCase() } -> "Add an upper-case letter."
        password.none { it.isLowerCase() } -> "Add a lower-case letter."
        password.none { it.isDigit() } -> "Add a digit."
        password.all { it.isLetterOrDigit() } -> "Add a symbol (for example @ # \$ !)."
        password.any { it.isWhitespace() } -> "Spaces are not allowed."
        username != null && username.length >= 3 && password.contains(username, ignoreCase = true) ->
            "Password must not contain the username."
        else -> null
    }
}
