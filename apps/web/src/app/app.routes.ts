import { Routes } from '@angular/router';
import { AppShell } from './layout/app-shell/app-shell';

export const routes: Routes = [
  {
    path: '',
    component: AppShell,
    children: [
      {
        path: '',
        pathMatch: 'full',
        redirectTo: 'overview',
      },
      {
        path: 'incidents',
        loadComponent: () =>
          import('./features/incidents').then((module) => module.IncidentsPage),
      },
      {
        path: 'incidents/:reportId',
        loadComponent: () =>
          import('./features/incidents').then((module) => module.IncidentDetailPage),
      },
      {
        path: 'review-queue',
        loadComponent: () =>
          import('./features/review-queue').then((module) => module.ReviewQueuePage),
      },
      {
        path: 'review-queue/:reportId/:analysisVersion',
        loadComponent: () =>
          import('./features/review-queue').then((module) => module.ReviewReportPage),
      },
      {
        path: 'overview',
        loadComponent: () =>
          import('./features/overview/overview-page').then((module) => module.OverviewPage),
      },
      {
        path: 'ai-operations',
        loadComponent: () =>
          import('./features/ai-operations/ai-operations-page').then(
            (module) => module.AiOperationsPage,
          ),
      },
    ],
  },
  {
    path: '**',
    redirectTo: 'overview',
  },
];
