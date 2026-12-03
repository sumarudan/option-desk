package com.optiondesk.app.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.optiondesk.app.data.User
import com.optiondesk.app.security.PasswordPolicy
import kotlinx.coroutines.delay

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun UsersScreen(vm: UsersViewModel) {
    val users by vm.users.collectAsState()
    val me by vm.current.collectAsState()
    val audit by vm.audit.collectAsState()
    val msg by vm.message.collectAsState()
    val self = me ?: return
    var adding by remember { mutableStateOf(false) }
    var pwTarget by remember { mutableStateOf<User?>(null) }
    var deleteTarget by remember { mutableStateOf<User?>(null) }
    LaunchedEffect(msg) { if (msg != null) { delay(4000); vm.clearMessage() } }

    val visible = if (self.isAdmin) users.sortedWith(compareByDescending<User> { it.isDefault }.thenBy { it.username.lowercase() })
    else users.filter { it.id == self.id }

    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        msg?.let { (ok, text) -> SectionCard { Text(text, color = if (ok) OD.Green else OD.Red, fontSize = 13.sp) } }

        if (self.usesDefaultPassword) {
            SectionCard {
                Text("You are using the default password. Change it now.", color = OD.Yellow, fontWeight = FontWeight.Bold)
                Button(onClick = { pwTarget = self }) { Text("Change my password") }
            }
        }

        SectionCard(if (self.isAdmin) "Users (${users.size})" else "My account") {
            if (self.isAdmin) {
                Button(onClick = { adding = true }, modifier = Modifier.fillMaxWidth()) { Text("Add user") }
            }
            visible.forEachIndexed { i, u ->
                if (i > 0) HorizontalDivider(color = OD.Line)
                Column(Modifier.padding(vertical = 6.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text(u.username, fontWeight = FontWeight.Bold, fontSize = 16.sp)
                        Pill(if (u.isAdmin) "ADMIN" else "USER", if (u.isAdmin) OD.Gold else OD.Blue)
                        if (u.isDefault) Pill("DEFAULT · PROTECTED", OD.Cyan)
                        if (u.id == self.id) Pill("YOU", OD.Green)
                        if (u.lockedUntil > System.currentTimeMillis()) Pill("LOCKED", OD.Red, filled = true)
                    }
                    u.googleEmail?.let { Text("Google: $it", color = OD.Muted, fontSize = 12.sp) }
                    Text("Last login: ${dateTimeText(u.lastLoginAt)} · created ${dateTimeText(u.createdAt)}", color = OD.Muted, fontSize = 11.sp)
                    if (u.usesDefaultPassword) Text("Default password still in use", color = OD.Yellow, fontSize = 11.sp)
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        OutlinedButton(onClick = { pwTarget = u }) { Text("Change password", fontSize = 12.sp) }
                        if (self.isAdmin && !u.isDefault && u.id != self.id) {
                            OutlinedButton(onClick = { vm.setAdmin(u, !u.isAdmin) }) {
                                Text(if (u.isAdmin) "Make user" else "Make admin", fontSize = 12.sp)
                            }
                            TextButton(onClick = { deleteTarget = u }) { Text("Delete", color = OD.Red, fontSize = 12.sp) }
                        }
                        if (self.isAdmin && u.failedAttempts > 0) {
                            TextButton(onClick = { vm.unlock(u) }) { Text("Unlock", fontSize = 12.sp) }
                        }
                    }
                }
            }
        }

        if (self.isAdmin) {
            SectionCard("Security log") {
                if (audit.isEmpty()) Text("No events yet.", color = OD.Muted, fontSize = 12.sp)
                audit.take(60).forEach { e ->
                    Text("${timeText(e.time)}  ${e.user}: ${e.action}", fontSize = 11.sp,
                        color = if (e.action.startsWith("Failed")) OD.Yellow else OD.Muted)
                }
            }
        }
    }

    if (adding) AddUserDialog(onSubmit = { u, p, c, a -> vm.addUser(u, p, c, a) }, onDismiss = { adding = false })
    pwTarget?.let { t ->
        ChangePasswordDialog(t.username, needCurrent = t.id == self.id,
            onSubmit = { cur, new, conf -> vm.changePassword(t, cur, new, conf) }, onDismiss = { pwTarget = null })
    }
    deleteTarget?.let { t ->
        ConfirmDialog("Delete ${t.username}?", "The user can no longer log in. This cannot be undone.", "Delete",
            onConfirm = { vm.delete(t) }, onDismiss = { deleteTarget = null })
    }
}

@Composable
private fun AddUserDialog(onSubmit: (String, String, String, Boolean) -> Unit, onDismiss: () -> Unit) {
    var name by remember { mutableStateOf("") }
    var pass by remember { mutableStateOf("") }
    var conf by remember { mutableStateOf("") }
    var admin by remember { mutableStateOf(false) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Add user") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(name, { name = it.trim() }, label = { Text("Username") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                PasswordField(pass, { pass = it }, "Password")
                PasswordField(conf, { conf = it }, "Confirm password", imeAction = ImeAction.Done)
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(admin, { admin = it })
                    Text("Administrator (can manage users and settings)", fontSize = 13.sp)
                }
                Text(PasswordPolicy.RULES, fontSize = 11.sp, color = OD.Muted)
            }
        },
        confirmButton = { TextButton(onClick = { onSubmit(name, pass, conf, admin); onDismiss() }, enabled = name.isNotBlank()) { Text("Add") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}
