import { Injectable, inject, signal } from '@angular/core';
import { Subscription } from 'rxjs';
import { HazardApiClient, toApiError } from '../api';

export type HealthStatus = 'checking' | 'online' | 'offline';

@Injectable({ providedIn: 'root' })
export class HealthFacade {
  private readonly api = inject(HazardApiClient);
  private activeRequest: Subscription | null = null;

  private readonly statusState = signal<HealthStatus>('checking');
  private readonly lastCheckedAtState = signal<Date | null>(null);
  private readonly errorMessageState = signal<string | null>(null);

  readonly status = this.statusState.asReadonly();
  readonly lastCheckedAt = this.lastCheckedAtState.asReadonly();
  readonly errorMessage = this.errorMessageState.asReadonly();

  refresh(): void {
    this.activeRequest?.unsubscribe();
    this.statusState.set('checking');
    this.errorMessageState.set(null);

    this.activeRequest = this.api.getHealth().subscribe({
      next: () => {
        this.statusState.set('online');
        this.lastCheckedAtState.set(new Date());
        this.errorMessageState.set(null);
      },
      error: (error: unknown) => {
        this.statusState.set('offline');
        this.lastCheckedAtState.set(new Date());
        this.errorMessageState.set(toApiError(error).message);
      },
    });
  }
}
