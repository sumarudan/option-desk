package com.optiondesk.app.ui

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.optiondesk.app.R
import com.optiondesk.app.security.PasswordPolicy
import java.text.DecimalFormat
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

// ------------------------------------------------------------------ palette (same meaning as stock60's report colours)
object OD {
    val Bg = Color(0xFF0B1424)
    val Surface = Color(0xFF13213A)
    val Surface2 = Color(0xFF1A2C4A)
    val Line = Color(0xFF2A3F63)
    val Text = Color(0xFFE6EDF7)
    val Muted = Color(0xFF93A4BF)
    val Blue = Color(0xFF4F9CF9)
    val Gold = Color(0xFFFBBF24)
    val Green = Color(0xFF22C55E)
    val Red = Color(0xFFEF4444)
    val Cyan = Color(0xFF22D3EE)
    val Yellow = Color(0xFFFACC15)

    fun state(s: String?) = when (s) {
        "TRIGGERED" -> Green
        "READY" -> Cyan
        "WAIT" -> Yellow
        "REJECTED" -> Red
        else -> Muted
    }

    fun side(long: Boolean) = if (long) Green else Red

    fun timeframe(tf: String) = when (tf) {
        "15min" -> Color(0xFFA78BFA)
        "30min" -> Color(0xFF60A5FA)
        "1hour" -> Color(0xFF34D399)
        "1day" -> Color(0xFFF59E0B)
        else -> Muted
    }
}

private val scheme = darkColorScheme(
    primary = OD.Blue, onPrimary = Color.White, secondary = OD.Gold, onSecondary = Color.Black,
    background = OD.Bg, onBackground = OD.Text, surface = OD.Surface, onSurface = OD.Text,
    surfaceVariant = OD.Surface2, onSurfaceVariant = OD.Muted, outline = OD.Line, error = OD.Red,
    surfaceContainer = OD.Surface, surfaceContainerHigh = OD.Surface2, surfaceContainerHighest = OD.Surface2,
    surfaceContainerLow = OD.Surface, surfaceContainerLowest = OD.Bg,
)

@Composable
fun OptionDeskTheme(content: @Composable () -> Unit) = MaterialTheme(colorScheme = scheme, content = content)

// ------------------------------------------------------------------ formatting
private val num2 = DecimalFormat("#,##0.00")
private val num0 = DecimalFormat("#,##0")
fun fmt(v: Double?, decimals: Int = 2): String = when {
    v == null || v.isNaN() -> "—"
    decimals == 0 -> num0.format(v)
    else -> num2.format(v)
}
fun pct(v: Double?): String = if (v == null || v.isNaN()) "—" else String.format(Locale.US, "%+.2f%%", v)
fun timeText(ms: Long): String = if (ms <= 0) "—" else SimpleDateFormat("dd-MMM HH:mm:ss", Locale.US).format(Date(ms))
fun dateTimeText(ms: Long?): String = if (ms == null || ms <= 0) "never" else SimpleDateFormat("dd-MMM-yyyy HH:mm", Locale.US).format(Date(ms))

// ------------------------------------------------------------------ components
@Composable
fun Logo(size: Dp) = Image(painterResource(R.drawable.ic_logo), contentDescription = "Option Desk logo", modifier = Modifier.size(size))

@Composable
fun SectionCard(title: String? = null, modifier: Modifier = Modifier, content: @Composable () -> Unit) {
    Card(
        modifier = modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(containerColor = OD.Surface),
        shape = RoundedCornerShape(14.dp),
    ) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            if (title != null) Text(title, fontWeight = FontWeight.Bold, fontSize = 16.sp, color = OD.Text)
            content()
        }
    }
}

@Composable
fun Pill(text: String, color: Color, filled: Boolean = false, modifier: Modifier = Modifier) {
    Text(
        text,
        color = if (filled) Color.Black else color,
        fontSize = 11.sp,
        fontWeight = FontWeight.Bold,
        modifier = modifier
            .background(if (filled) color else color.copy(alpha = 0.16f), RoundedCornerShape(50))
            .padding(PaddingValues(horizontal = 8.dp, vertical = 3.dp)),
    )
}

@Composable
fun LabeledValue(label: String, value: String, color: Color = OD.Text, modifier: Modifier = Modifier) {
    Column(modifier) {
        Text(label, fontSize = 10.sp, color = OD.Muted)
        Text(value, fontSize = 13.sp, color = color, fontWeight = FontWeight.SemiBold, fontFamily = FontFamily.Monospace)
    }
}

@Composable
fun PasswordField(
    value: String, onChange: (String) -> Unit, label: String, modifier: Modifier = Modifier,
    imeAction: ImeAction = ImeAction.Next, onDone: (() -> Unit)? = null,
) {
    var show by remember { mutableStateOf(false) }
    OutlinedTextField(
        value = value, onValueChange = onChange, label = { Text(label) }, singleLine = true,
        visualTransformation = if (show) VisualTransformation.None else PasswordVisualTransformation(),
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, imeAction = imeAction, autoCorrectEnabled = false),
        keyboardActions = androidx.compose.foundation.text.KeyboardActions(onDone = { onDone?.invoke() }),
        trailingIcon = { TextButton(onClick = { show = !show }) { Text(if (show) "Hide" else "Show", fontSize = 12.sp) } },
        modifier = modifier.fillMaxWidth(),
    )
}

@Composable
fun ConfirmDialog(title: String, text: String, confirm: String, onConfirm: () -> Unit, onDismiss: () -> Unit) = AlertDialog(
    onDismissRequest = onDismiss,
    title = { Text(title) },
    text = { Text(text) },
    confirmButton = { TextButton(onClick = { onConfirm(); onDismiss() }) { Text(confirm, color = OD.Red) } },
    dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
)

/** Change password: [needCurrent] = the user is changing their own password. */
@Composable
fun ChangePasswordDialog(
    username: String, needCurrent: Boolean, onSubmit: (current: String?, new: String, confirm: String) -> Unit, onDismiss: () -> Unit,
) {
    var cur by remember { mutableStateOf("") }
    var new by remember { mutableStateOf("") }
    var conf by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Change password - $username") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                if (needCurrent) PasswordField(cur, { cur = it }, "Current password")
                PasswordField(new, { new = it }, "New password")
                PasswordField(conf, { conf = it }, "Confirm new password", imeAction = ImeAction.Done)
                Text(PasswordPolicy.RULES, fontSize = 11.sp, color = OD.Muted)
            }
        },
        confirmButton = {
            TextButton(onClick = { onSubmit(if (needCurrent) cur else null, new, conf); onDismiss() }, enabled = new.isNotEmpty()) {
                Text("Change")
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
fun KeyValueRow(key: String, value: String, valueColor: Color = OD.Text) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
        Text(key, color = OD.Muted, fontSize = 13.sp)
        Spacer(Modifier.size(12.dp))
        Text(value, color = valueColor, fontSize = 13.sp, fontWeight = FontWeight.Medium)
    }
}

@Composable
fun VSpace(h: Dp) = Spacer(Modifier.height(h))
