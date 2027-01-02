import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, map, throwError } from 'rxjs';
import {
  ASRSImportRequest,
  AiOperationsResponse,
  AnalysisProfile,
  CreateHumanReviewRequest,
  HealthResponse,
  HumanReview,
  IncidentDetail,
  IncidentListFilters,
  IncidentListResponse,
  Job,
  NarrativeVersionResponse,
  OverviewResponse,
  PublishedAnalysis,
  ReviewQueueListResponse,
  ReviewQueueStatusFilter,
  ScheduleAnalysisRequest,
} from '../contracts';
import { toApiError } from './api-error';

interface ItemsEnvelope<T> {
  readonly items: readonly T[];
}

@Injectable({ providedIn: 'root' })
export class HazardApiClient {
  private readonly http = inject(HttpClient);

  getHealth(): Observable<HealthResponse> {
    return this.http
      .get<HealthResponse>('/healthz')
      .pipe(catchError((error: unknown) => this.handleError(error)));
  }

  listProfiles(): Observable<readonly AnalysisProfile[]> {
    return this.http
      .get<readonly AnalysisProfile[] | ItemsEnvelope<AnalysisProfile>>(
        '/v1/analysis-profiles',
      )
      .pipe(
        map((response) => this.unwrapItems(response)),
        catchError((error: unknown) => this.handleError(error)),
      );
  }

  importAsrs(payload: ASRSImportRequest): Observable<NarrativeVersionResponse> {
    return this.http
      .post<NarrativeVersionResponse>('/v1/imports/asrs', payload)
      .pipe(catchError((error: unknown) => this.handleError(error)));
  }

  scheduleAnalysis(
    reportId: string,
    payload: ScheduleAnalysisRequest,
  ): Observable<Job> {
    const url = `/v1/reports/${this.encodeSegment(reportId)}/analysis-jobs`;
    return this.http
      .post<Job>(url, payload)
      .pipe(catchError((error: unknown) => this.handleError(error)));
  }

  getJob(jobId: string): Observable<Job> {
    const url = `/v1/analysis-jobs/${this.encodeSegment(jobId)}`;
    return this.http
      .get<Job>(url)
      .pipe(catchError((error: unknown) => this.handleError(error)));
  }

  getAnalysis(
    reportId: string,
    analysisVersion: string,
  ): Observable<PublishedAnalysis> {
    const url = `/v1/reports/${this.encodeSegment(reportId)}/analyses/${this.encodeSegment(analysisVersion)}`;
    return this.http
      .get<PublishedAnalysis>(url)
      .pipe(catchError((error: unknown) => this.handleError(error)));
  }

  listIncidents(filters?: IncidentListFilters): Observable<IncidentListResponse> {
    let params = new HttpParams();
    if (filters?.q !== undefined && filters.q.trim().length > 0) {
      params = params.set('q', filters.q.trim());
    }
    if (filters?.job_state !== undefined) {
      params = params.set('job_state', filters.job_state);
    }
    if (filters?.analysis_status !== undefined) {
      params = params.set('analysis_status', filters.analysis_status);
    }
    if (filters?.review_state !== undefined) {
      params = params.set('review_state', filters.review_state);
    }
    if (filters?.limit !== undefined) {
      params = params.set('limit', String(filters.limit));
    }

    return this.http
      .get<IncidentListResponse>('/v1/incidents', { params })
      .pipe(catchError((error: unknown) => this.handleError(error)));
  }

  getIncident(reportId: string): Observable<IncidentDetail> {
    const url = `/v1/incidents/${this.encodeSegment(reportId)}`;
    return this.http
      .get<IncidentDetail>(url)
      .pipe(catchError((error: unknown) => this.handleError(error)));
  }

  listReviewQueue(
    status?: ReviewQueueStatusFilter,
    limit?: number,
    offset?: number,
  ): Observable<ReviewQueueListResponse> {
    let params = new HttpParams();
    if (status !== undefined) {
      params = params.set('status', status);
    }
    if (limit !== undefined) {
      params = params.set('limit', String(limit));
    }
    if (offset !== undefined && offset > 0) {
      params = params.set('offset', String(offset));
    }

    return this.http
      .get<ReviewQueueListResponse>('/v1/review-queue', { params })
      .pipe(catchError((error: unknown) => this.handleError(error)));
  }

  listAnalysisReviews(
    reportId: string,
    analysisVersion: string,
  ): Observable<readonly HumanReview[]> {
    const url = `/v1/reports/${this.encodeSegment(reportId)}/analyses/${this.encodeSegment(analysisVersion)}/reviews`;
    return this.http
      .get<readonly HumanReview[] | ItemsEnvelope<HumanReview>>(url)
      .pipe(
        map((response) => this.unwrapItems(response)),
        catchError((error: unknown) => this.handleError(error)),
      );
  }

  createHumanReview(
    reportId: string,
    analysisVersion: string,
    payload: CreateHumanReviewRequest,
  ): Observable<HumanReview> {
    const url = `/v1/reports/${this.encodeSegment(reportId)}/analyses/${this.encodeSegment(analysisVersion)}/reviews`;
    return this.http
      .post<HumanReview>(url, payload)
      .pipe(catchError((error: unknown) => this.handleError(error)));
  }

  getOverview(days?: number): Observable<OverviewResponse> {
    let params = new HttpParams();
    if (days !== undefined) {
      params = params.set('days', String(days));
    }

    return this.http
      .get<OverviewResponse>('/v1/overview', { params })
      .pipe(catchError((error: unknown) => this.handleError(error)));
  }

  getAiOperations(profileId?: string | null): Observable<AiOperationsResponse> {
    let params = new HttpParams();
    if (
      profileId !== undefined &&
      profileId !== null &&
      profileId.trim().length > 0
    ) {
      params = params.set('profile_id', profileId.trim());
    }

    return this.http
      .get<AiOperationsResponse>('/v1/ai-operations', { params })
      .pipe(catchError((error: unknown) => this.handleError(error)));
  }

  private encodeSegment(value: string): string {
    return encodeURIComponent(value);
  }

  private unwrapItems<T>(
    payload: readonly T[] | ItemsEnvelope<T>,
  ): readonly T[] {
    return 'items' in payload ? payload.items : payload;
  }

  private handleError(error: unknown): Observable<never> {
    return throwError(() => toApiError(error));
  }
}
