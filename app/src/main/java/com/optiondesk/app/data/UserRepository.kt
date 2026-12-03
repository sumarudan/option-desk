package com.optiondesk.app.data

import com.optiondesk.app.security.PasswordHasher
import com.optiondesk.app.security.PasswordPolicy
import com.optiondesk.app.security.SecurePrefs
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.util.UUID
import kotlin.math.min

enum class Role { ADMIN, USER }

data class User(
    val id: String,
    val username: String,
    val passwordHash: String,
    val role: Role,
    val isDefault: Boolean,
    val googleEmail: String?,
    val displayName: String?,
    val createdAt: Long,
    val lastLoginAt: Long?,
    val passwordChangedAt: Long?,
    val failedAttempts: Int,
    val lockedUntil: Long,
) {
    val isAdmin get() = role == Role.ADMIN
    val usesDefaultPassword get() = isDefault && passwordChangedAt == null

    fun toJson(): JSONObject = JSONObject()
        .put("id", id).put("username", username).put("passwordHash", passwordHash).put("role", role.name)
        .put("isDefault", isDefault).put("googleEmail", googleEmail ?: JSONObject.NULL)
        .put("displayName", displayName ?: JSONObject.NULL).put("createdAt", createdAt)
        .put("lastLoginAt", lastLoginAt ?: JSONObject.NULL).put("passwordChangedAt", passwordChangedAt ?: JSONObject.NULL)
        .put("failedAttempts", failedAttempts).put("lockedUntil", lockedUntil)

    companion object {
        fun fromJson(o: JSONObject) = User(
            id = o.getString("id"),
            username = o.getString("username"),
            passwordHash = o.getString("passwordHash"),
            role = runCatching { Role.valueOf(o.getString("role")) }.getOrDefault(Role.USER),
            isDefault = o.optBoolean("isDefault", false),
            googleEmail = o.optStringOrNull("googleEmail"),
            displayName = o.optStringOrNull("displayName"),
            createdAt = o.optLong("createdAt"),
            lastLoginAt = if (o.isNull("lastLoginAt")) null else o.optLong("lastLoginAt"),
            passwordChangedAt = if (o.isNull("passwordChangedAt")) null else o.optLong("passwordChangedAt"),
            failedAttempts = o.optInt("failedAttempts", 0),
            lockedUntil = o.optLong("lockedUntil", 0L),
        )
    }
}

fun JSONObject.optStringOrNull(key: String): String? = if (!has(key) || isNull(key)) null else optString(key)

sealed class AuthResult {
    data class Success(val user: User) : AuthResult()
    data class Invalid(val attemptsLeft: Int) : AuthResult()
    data class Locked(val untilMillis: Long) : AuthResult()
}

class UserException(message: String) : Exception(message)

/**
 * Local user store (encrypted). The default user "Master" is created on first start, is always an
 * administrator and can never be deleted or demoted - only its password can be changed.
 */
class UserRepository(private val store: SecurePrefs, private val audit: AuditLog) {
    companion object {
        const val DEFAULT_USERNAME = "Master"
        const val DEFAULT_PASSWORD = "Master@54"
        private const val KEY = "users_v1"
        private const val SCHEMA_KEY = "users_schema"
        private const val SCHEMA = 1
        private const val MAX_ATTEMPTS = 5
        private val USERNAME_RE = Regex("^[A-Za-z0-9._@-]{3,40}$")
    }

    private val mutex = Mutex()
    private val _users = MutableStateFlow<List<User>>(emptyList())
    val users: StateFlow<List<User>> = _users.asStateFlow()

    suspend fun init() = mutex.withLock {
        withContext(Dispatchers.Default) {
            var list = load()
            val master = list.firstOrNull { it.username.equals(DEFAULT_USERNAME, true) }
            if (master == null) {
                list = list + User(
                    id = UUID.randomUUID().toString(), username = DEFAULT_USERNAME,
                    passwordHash = PasswordHasher.hash(DEFAULT_PASSWORD), role = Role.ADMIN, isDefault = true,
                    googleEmail = null, displayName = "Default administrator", createdAt = System.currentTimeMillis(),
                    lastLoginAt = null, passwordChangedAt = null, failedAttempts = 0, lockedUntil = 0,
                )
                audit.add("system", "Default user $DEFAULT_USERNAME created")
            } else if (!master.isDefault || master.role != Role.ADMIN) {
                list = list.map { if (it.id == master.id) it.copy(isDefault = true, role = Role.ADMIN) else it }
            }
            save(list)
        }
    }

    fun byId(id: String) = _users.value.firstOrNull { it.id == id }
    fun byGoogleEmail(email: String) = _users.value.firstOrNull { it.googleEmail.equals(email, ignoreCase = true) }

    suspend fun authenticate(username: String, password: String): AuthResult = mutex.withLock {
        withContext(Dispatchers.Default) {
            val now = System.currentTimeMillis()
            val list = _users.value
            val u = list.firstOrNull { it.username.equals(username.trim(), ignoreCase = true) }
            if (u == null) {
                PasswordHasher.verify(password, DUMMY_HASH)   // same work either way: no username probing by timing
                audit.add(username.take(40), "Failed login (unknown user)")
                return@withContext AuthResult.Invalid(MAX_ATTEMPTS)
            }
            if (u.lockedUntil > now) return@withContext AuthResult.Locked(u.lockedUntil)
            if (PasswordHasher.verify(password, u.passwordHash)) {
                save(list.map { if (it.id == u.id) it.copy(failedAttempts = 0, lockedUntil = 0, lastLoginAt = now) else it })
                audit.add(u.username, "Logged in")
                AuthResult.Success(byId(u.id)!!)
            } else {
                val fails = u.failedAttempts + 1
                val lockMs = if (fails >= MAX_ATTEMPTS) min(30L * 60_000, 30_000L shl min(fails - MAX_ATTEMPTS, 6)) else 0L
                save(list.map { if (it.id == u.id) it.copy(failedAttempts = fails, lockedUntil = if (lockMs > 0) now + lockMs else 0) else it })
                audit.add(u.username, if (lockMs > 0) "Failed login - locked for ${lockMs / 1000}s" else "Failed login")
                if (lockMs > 0) AuthResult.Locked(now + lockMs) else AuthResult.Invalid(MAX_ATTEMPTS - fails)
            }
        }
    }

    suspend fun loginWithGoogle(email: String): User? = mutex.withLock {
        val u = _users.value.firstOrNull { it.googleEmail.equals(email, true) } ?: return@withLock null
        if (u.lockedUntil > System.currentTimeMillis()) return@withLock null
        save(_users.value.map { if (it.id == u.id) it.copy(lastLoginAt = System.currentTimeMillis(), failedAttempts = 0) else it })
        audit.add(u.username, "Logged in with Google ($email)")
        byId(u.id)
    }

    suspend fun addUser(
        actor: String, username: String, password: String, role: Role,
        googleEmail: String? = null, displayName: String? = null,
    ): User = mutex.withLock {
        withContext(Dispatchers.Default) {
            val name = username.trim()
            if (!USERNAME_RE.matches(name)) throw UserException("Username: 3-40 letters, digits or . _ @ -")
            if (_users.value.any { it.username.equals(name, true) }) throw UserException("User '$name' already exists.")
            if (googleEmail != null && byGoogleEmail(googleEmail) != null) throw UserException("$googleEmail is already registered.")
            PasswordPolicy.check(password, name)?.let { throw UserException(it) }
            val u = User(
                id = UUID.randomUUID().toString(), username = name, passwordHash = PasswordHasher.hash(password),
                role = role, isDefault = false, googleEmail = googleEmail, displayName = displayName,
                createdAt = System.currentTimeMillis(), lastLoginAt = null, passwordChangedAt = System.currentTimeMillis(),
                failedAttempts = 0, lockedUntil = 0,
            )
            save(_users.value + u)
            audit.add(actor, "Created user $name (${role.name.lowercase()})" + (googleEmail?.let { " via Google $it" } ?: ""))
            u
        }
    }

    /** A user changes their own password (current password required) or an admin resets someone else's. */
    suspend fun changePassword(actor: User, targetId: String, newPassword: String, currentPassword: String?) = mutex.withLock {
        withContext(Dispatchers.Default) {
            val t = byId(targetId) ?: throw UserException("User not found.")
            val self = actor.id == t.id
            if (!self && !actor.isAdmin) throw UserException("Only an administrator can change another user's password.")
            if (self && (currentPassword == null || !PasswordHasher.verify(currentPassword, t.passwordHash)))
                throw UserException("Current password is wrong.")
            PasswordPolicy.check(newPassword, t.username)?.let { throw UserException(it) }
            if (PasswordHasher.verify(newPassword, t.passwordHash)) throw UserException("New password must differ from the old one.")
            save(_users.value.map {
                if (it.id == t.id) it.copy(passwordHash = PasswordHasher.hash(newPassword), passwordChangedAt = System.currentTimeMillis(),
                    failedAttempts = 0, lockedUntil = 0) else it
            })
            audit.add(actor.username, if (self) "Changed own password" else "Reset password of ${t.username}")
        }
    }

    suspend fun deleteUser(actor: User, targetId: String) = mutex.withLock {
        val t = byId(targetId) ?: throw UserException("User not found.")
        if (!actor.isAdmin) throw UserException("Only an administrator can delete users.")
        if (t.isDefault) throw UserException("The default user ${t.username} cannot be deleted.")
        if (t.id == actor.id) throw UserException("You cannot delete yourself.")
        save(_users.value.filterNot { it.id == t.id })
        audit.add(actor.username, "Deleted user ${t.username}")
    }

    suspend fun setRole(actor: User, targetId: String, role: Role) = mutex.withLock {
        val t = byId(targetId) ?: throw UserException("User not found.")
        if (!actor.isAdmin) throw UserException("Only an administrator can change roles.")
        if (t.isDefault) throw UserException("The default user is always an administrator.")
        if (t.id == actor.id) throw UserException("You cannot change your own role.")
        save(_users.value.map { if (it.id == t.id) it.copy(role = role) else it })
        audit.add(actor.username, "Set ${t.username} to ${role.name.lowercase()}")
    }

    suspend fun unlock(actor: User, targetId: String) = mutex.withLock {
        if (!actor.isAdmin) throw UserException("Only an administrator can unlock users.")
        val t = byId(targetId) ?: throw UserException("User not found.")
        save(_users.value.map { if (it.id == t.id) it.copy(failedAttempts = 0, lockedUntil = 0) else it })
        audit.add(actor.username, "Unlocked ${t.username}")
    }

    private fun load(): List<User> = runCatching {
        val arr = JSONArray(store.getString(KEY) ?: "[]")
        (0 until arr.length()).map { User.fromJson(arr.getJSONObject(it)) }
    }.getOrDefault(emptyList())

    private fun save(list: List<User>) {
        val arr = JSONArray()
        list.forEach { arr.put(it.toJson()) }
        store.putString(KEY, arr.toString())
        store.putInt(SCHEMA_KEY, SCHEMA)
        _users.value = list
    }

    private val DUMMY_HASH by lazy { PasswordHasher.hash("dummy-Password-1!") }
}

/** Security audit trail (encrypted, last 300 events). */
class AuditLog(private val store: SecurePrefs) {
    data class Entry(val time: Long, val user: String, val action: String)

    private val lock = Any()
    private val _entries = MutableStateFlow(load())
    val entries: StateFlow<List<Entry>> = _entries.asStateFlow()

    fun add(user: String, action: String) = synchronized(lock) {
        val list = (listOf(Entry(System.currentTimeMillis(), user, action)) + _entries.value).take(300)
        val arr = JSONArray()
        list.forEach { arr.put(JSONObject().put("t", it.time).put("u", it.user).put("a", it.action)) }
        store.putString("audit_v1", arr.toString())
        _entries.value = list
    }

    private fun load(): List<Entry> = runCatching {
        val arr = JSONArray(store.getString("audit_v1") ?: "[]")
        (0 until arr.length()).map { arr.getJSONObject(it).let { o -> Entry(o.getLong("t"), o.getString("u"), o.getString("a")) } }
    }.getOrDefault(emptyList())
}
