@file:OptIn(androidx.compose.material3.ExperimentalMaterial3Api::class)

package com.optiondesk.app.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.List
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.optiondesk.app.OptionDeskApp
import com.optiondesk.app.data.User

private enum class Tab(val label: String, val icon: ImageVector) {
    SCANNER("Scanner", Icons.Filled.Search),
    RESULTS("Results", Icons.Filled.List),
    SETTINGS("Settings", Icons.Filled.Settings),
    USERS("Users", Icons.Filled.Person),
}

@Composable
fun AppRoot(app: OptionDeskApp) {
    val ready by app.ready.collectAsState()
    val user by app.session.current.collectAsState()
    OptionDeskTheme {
        Surface(Modifier.fillMaxSize(), color = OD.Bg) {
            val u = user
            when {
                !ready -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(16.dp)) {
                        Logo(96.dp)
                        CircularProgressIndicator()
                    }
                }
                u == null -> LoginScreen(viewModel())
                else -> MainScaffold(app, u)
            }
        }
    }
}

@Composable
private fun MainScaffold(app: OptionDeskApp, user: User) {
    var tab by rememberSaveable { mutableStateOf(Tab.SCANNER) }
    var menu by remember { mutableStateOf(false) }
    var changePw by remember { mutableStateOf(false) }
    val settings by app.settings.settings.collectAsState()
    val scannerVm: ScannerViewModel = viewModel()
    val resultsVm: ResultsViewModel = viewModel()
    val settingsVm: SettingsViewModel = viewModel()
    val usersVm: UsersViewModel = viewModel()

    Scaffold(
        containerColor = OD.Bg,
        topBar = {
            TopAppBar(
                title = {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Logo(30.dp)
                        Column {
                            Text("Option Desk", fontWeight = FontWeight.Bold, fontSize = 18.sp)
                            Text("${user.username} · ${if (user.isAdmin) "admin" else "user"}", color = OD.Muted, fontSize = 11.sp)
                        }
                    }
                },
                actions = {
                    IconButton(onClick = { menu = true }) { Icon(Icons.Filled.MoreVert, "Menu") }
                    DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {
                        DropdownMenuItem(text = { Text("Change my password") }, onClick = { menu = false; changePw = true })
                        DropdownMenuItem(text = { Text("Lock") }, onClick = {
                            menu = false
                            app.audit.add(user.username, "Locked the app")
                            app.session.logout()
                        })
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(containerColor = OD.Surface),
            )
        },
        bottomBar = {
            NavigationBar(containerColor = OD.Surface) {
                Tab.entries.forEach { t ->
                    NavigationBarItem(
                        selected = tab == t, onClick = { tab = t },
                        icon = { Icon(t.icon, t.label) },
                        label = { Text(if (t == Tab.USERS && !user.isAdmin) "Account" else t.label) },
                        colors = NavigationBarItemDefaults.colors(indicatorColor = OD.Surface2),
                    )
                }
            }
        },
    ) { pad ->
        Box(Modifier.padding(pad)) {
            when (tab) {
                Tab.SCANNER -> ScannerScreen(scannerVm, settings, app.settings.folder().absolutePath,
                    onOpenResults = { tab = Tab.RESULTS }, onOpenSettings = { tab = Tab.SETTINGS })
                Tab.RESULTS -> ResultsScreen(resultsVm, settings.liveTracking, settings.refreshSeconds)
                Tab.SETTINGS -> SettingsScreen(settingsVm, user.isAdmin)
                Tab.USERS -> UsersScreen(usersVm)
            }
        }
    }

    if (changePw) {
        ChangePasswordDialog(user.username, needCurrent = true,
            onSubmit = { cur, new, conf -> usersVm.changePassword(user, cur, new, conf); tab = Tab.USERS },
            onDismiss = { changePw = false })
    }
}
