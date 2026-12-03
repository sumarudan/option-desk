package com.optiondesk.app.ui

import android.app.Activity
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.optiondesk.app.BuildConfig
import com.optiondesk.app.auth.GoogleAccount
import com.optiondesk.app.auth.GoogleAuth
import com.optiondesk.app.security.PasswordPolicy

@Composable
fun LoginScreen(vm: AuthViewModel) {
    val s by vm.state.collectAsState()
    val activity = LocalContext.current as Activity

    Box(Modifier.fillMaxSize().imePadding(), contentAlignment = Alignment.Center) {
        Column(
            Modifier.widthIn(max = 420.dp).fillMaxWidth().verticalScroll(rememberScrollState()).padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Logo(96.dp)
            Text("Option Desk", fontSize = 28.sp, fontWeight = FontWeight.Bold, color = OD.Text)
            Text("F&O scanner  ·  v${BuildConfig.VERSION_NAME}", color = OD.Muted, fontSize = 13.sp)
            VSpace(8.dp)
            OutlinedTextField(
                value = s.username, onValueChange = vm::onUsername, label = { Text("Username") }, singleLine = true,
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Next, autoCorrectEnabled = false),
                modifier = Modifier.fillMaxWidth(),
            )
            PasswordField(s.password, vm::onPassword, "Password", imeAction = ImeAction.Done, onDone = vm::login)
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Checkbox(checked = s.remember, onCheckedChange = vm::onRemember)
                Text("Remember username and password", color = OD.Text, fontSize = 14.sp)
            }
            if (s.remember) {
                Text("Stored encrypted on this phone only (Android Keystore).", color = OD.Muted, fontSize = 11.sp,
                    modifier = Modifier.fillMaxWidth())
            }
            s.error?.let { Text(it, color = OD.Red, fontSize = 13.sp, modifier = Modifier.fillMaxWidth()) }
            Button(onClick = vm::login, enabled = !s.busy, modifier = Modifier.fillMaxWidth().height(48.dp)) {
                if (s.busy) CircularProgressIndicator(Modifier.size(20.dp), strokeWidth = 2.dp) else Text("Login", fontSize = 16.sp)
            }
            Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                HorizontalDivider(Modifier.weight(1f), color = OD.Line)
                Text("  or  ", color = OD.Muted, fontSize = 12.sp)
                HorizontalDivider(Modifier.weight(1f), color = OD.Line)
            }
            OutlinedButton(
                onClick = { vm.google(activity) }, enabled = !s.busy && GoogleAuth.configured,
                modifier = Modifier.fillMaxWidth().height(48.dp),
            ) { Text("Register / sign in with Google") }
            if (!GoogleAuth.configured) {
                Text("Google registration is switched off in this build (no Google client ID).", color = OD.Muted,
                    fontSize = 11.sp, modifier = Modifier.fillMaxWidth())
            }
        }
    }

    s.googleAccount?.let { acc -> GoogleRegisterDialog(acc, s.registerError, s.busy, vm::completeRegistration, vm::dismissRegister) }
}

@Composable
private fun GoogleRegisterDialog(
    acc: GoogleAccount, error: String?, busy: Boolean,
    onSubmit: (String, String, String) -> Unit, onDismiss: () -> Unit,
) {
    var username by remember { mutableStateOf(acc.email.substringBefore('@').filter { it.isLetterOrDigit() || it in "._-" }) }
    var pass by remember { mutableStateOf("") }
    var conf by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Create your Option Desk user") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Google account: ${acc.email}", color = OD.Muted, fontSize = 13.sp)
                OutlinedTextField(username, { username = it.trim() }, label = { Text("Username") }, singleLine = true,
                    modifier = Modifier.fillMaxWidth())
                PasswordField(pass, { pass = it }, "Password")
                PasswordField(conf, { conf = it }, "Confirm password", imeAction = ImeAction.Done)
                Text(PasswordPolicy.RULES + " Next time you can log in with this password or with Google.",
                    fontSize = 11.sp, color = OD.Muted)
                error?.let { Text(it, color = OD.Red, fontSize = 13.sp) }
            }
        },
        confirmButton = { TextButton(onClick = { onSubmit(username, pass, conf) }, enabled = !busy) { Text("Register") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}
