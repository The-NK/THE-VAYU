package com.vayu.agent.ui

import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.AutoAwesome
import androidx.compose.material.icons.rounded.History
import androidx.compose.material.icons.rounded.Memory
import androidx.compose.material.icons.rounded.Mic
import androidx.compose.material.icons.rounded.Shield
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import com.vayu.agent.ui.command.CommandScreen
import com.vayu.agent.ui.command.CommandViewModel
import com.vayu.agent.ui.screens.ActiveTaskScreen
import com.vayu.agent.ui.screens.AuditLogScreen
import com.vayu.agent.ui.screens.MemoryScreen
import com.vayu.agent.ui.screens.RoutinesScreen
import com.vayu.agent.ui.screens.SecurityPermissionsScreen
import com.vayu.agent.ui.theme.VayuObsidian
import com.vayu.agent.ui.theme.VayuSurface
import androidx.compose.runtime.collectAsState

sealed class VayuRoute(val route: String, val label: String, val icon: ImageVector) {
    data object Command : VayuRoute("command", "Vayu", Icons.Rounded.Mic)
    data object Audit : VayuRoute("audit", "Audit", Icons.Rounded.History)
    data object Memory : VayuRoute("memory", "Memory", Icons.Rounded.Memory)
    data object Routines : VayuRoute("routines", "Routines", Icons.Rounded.AutoAwesome)
    data object Security : VayuRoute("security", "Safety", Icons.Rounded.Shield)
}

@Composable
fun VayuNavHost(viewModel: CommandViewModel) {
    val navController = rememberNavController()
    val backStack by navController.currentBackStackEntryAsState()
    val currentRoute = backStack?.destination?.route
    val copy = uiCopy(viewModel.uiState.collectAsState().value.displayLocale)
    fun routeLabel(item: VayuRoute) = when (item) {
        VayuRoute.Command -> copy.navVayu
        VayuRoute.Audit -> copy.navAudit
        VayuRoute.Memory -> copy.navMemory
        VayuRoute.Routines -> copy.navRoutines
        VayuRoute.Security -> copy.navSafety
    }

    val navItems = listOf(
        VayuRoute.Command,
        VayuRoute.Audit,
        VayuRoute.Memory,
        VayuRoute.Routines,
        VayuRoute.Security
    )

    Scaffold(
        containerColor = VayuObsidian,
        bottomBar = {
            NavigationBar(containerColor = VayuSurface) {
                navItems.forEach { item ->
                    NavigationBarItem(
                        selected = currentRoute == item.route,
                        onClick = {
                            navController.navigate(item.route) {
                                popUpTo(VayuRoute.Command.route) { saveState = true }
                                launchSingleTop = true
                                restoreState = true
                            }
                        },
                        icon = { Icon(item.icon, contentDescription = routeLabel(item)) },
                        label = { Text(routeLabel(item)) }
                    )
                }
            }
        }
    ) { innerPadding ->
        NavHost(
            navController = navController,
            startDestination = VayuRoute.Command.route,
            modifier = Modifier.padding(innerPadding)
        ) {
            composable(VayuRoute.Command.route) {
                CommandScreen(
                    viewModel = viewModel,
                    onOpenSecurityDashboard = { navController.navigate(VayuRoute.Security.route) },
                    onOpenTaskDetail = { taskId -> navController.navigate("task/$taskId") }
                )
            }
            composable("task/{taskId}") { entry ->
                ActiveTaskScreen(
                    viewModel = viewModel,
                    taskId = entry.arguments?.getString("taskId")
                )
            }
            composable(VayuRoute.Audit.route) { AuditLogScreen(viewModel) }
            composable(VayuRoute.Memory.route) { MemoryScreen(viewModel) }
            composable(VayuRoute.Routines.route) { RoutinesScreen(viewModel) }
            composable(VayuRoute.Security.route) { SecurityPermissionsScreen(viewModel) }
        }
    }
}
