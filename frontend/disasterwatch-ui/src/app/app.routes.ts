import { Routes } from '@angular/router';
import { adminGuard, signedInGuard } from './core/auth.guard';

export const routes: Routes = [
  { path: '', title: 'DisasterWatch', loadComponent: () => import('./pages/landing.component').then((m) => m.LandingComponent) },
  { path: 'dashboard', title: 'Dashboard · DisasterWatch', loadComponent: () => import('./pages/dashboard.component').then((m) => m.DashboardComponent) },
  { path: 'dashboard/:id', title: 'Dashboard · DisasterWatch', loadComponent: () => import('./pages/dashboard.component').then((m) => m.DashboardComponent) },
  { path: 'subscriptions', title: 'Subscriptions · DisasterWatch', canActivate: [signedInGuard], loadComponent: () => import('./pages/subscriptions.component').then((m) => m.SubscriptionsComponent) },
  { path: 'notifications', title: 'Notifications · DisasterWatch', canActivate: [signedInGuard], loadComponent: () => import('./pages/notifications.component').then((m) => m.NotificationsComponent) },
  { path: 'admin', title: 'Admin · DisasterWatch', canActivate: [signedInGuard, adminGuard], loadComponent: () => import('./pages/admin.component').then((m) => m.AdminComponent) },
  { path: 'auth/callback', title: 'Signing in…', loadComponent: () => import('./pages/callback.component').then((m) => m.CallbackComponent) },
  { path: '**', redirectTo: '' },
];
