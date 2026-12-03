package com.optiondesk.app.auth

import android.app.Activity
import androidx.credentials.CredentialManager
import androidx.credentials.CustomCredential
import androidx.credentials.GetCredentialRequest
import androidx.credentials.exceptions.GetCredentialCancellationException
import androidx.credentials.exceptions.GetCredentialException
import com.google.android.libraries.identity.googleid.GetSignInWithGoogleOption
import com.google.android.libraries.identity.googleid.GoogleIdTokenCredential
import com.optiondesk.app.BuildConfig

data class GoogleAccount(val email: String, val name: String?)

/**
 * "Register with Google" through Android Credential Manager. Only the account's e-mail and name are
 * used (to create / find the local user). No Google API scopes and no contacts access are requested.
 */
object GoogleAuth {
    val configured get() = BuildConfig.GOOGLE_WEB_CLIENT_ID.isNotBlank()

    suspend fun pickAccount(activity: Activity): Result<GoogleAccount> {
        if (!configured) return Result.failure(
            IllegalStateException("Google sign-in is not set up in this build (optiondesk.googleWebClientId is empty).")
        )
        return try {
            val option = GetSignInWithGoogleOption.Builder(BuildConfig.GOOGLE_WEB_CLIENT_ID).build()
            val request = GetCredentialRequest.Builder().addCredentialOption(option).build()
            val cred = CredentialManager.create(activity).getCredential(activity, request).credential
            if (cred is CustomCredential && cred.type == GoogleIdTokenCredential.TYPE_GOOGLE_ID_TOKEN_CREDENTIAL) {
                val g = GoogleIdTokenCredential.createFrom(cred.data)
                Result.success(GoogleAccount(email = g.id, name = g.displayName))
            } else {
                Result.failure(IllegalStateException("Unexpected credential type"))
            }
        } catch (e: GetCredentialCancellationException) {
            Result.failure(IllegalStateException("Cancelled"))
        } catch (e: GetCredentialException) {
            Result.failure(IllegalStateException("Google sign-in failed: ${e.message ?: e.type}"))
        } catch (e: Exception) {
            Result.failure(IllegalStateException("Google sign-in failed: ${e.message}"))
        }
    }
}
