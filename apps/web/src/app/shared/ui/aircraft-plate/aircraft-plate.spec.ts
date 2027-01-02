import { TestBed } from '@angular/core/testing';
import { AircraftPlate } from './aircraft-plate';

describe('AircraftPlate', () => {
  it('falls back to a static silhouette when WebGL is unavailable', async () => {
    const fixture = TestBed.createComponent(AircraftPlate);
    await fixture.whenStable();
    const host: HTMLElement = fixture.nativeElement;

    expect(host.querySelector('svg')).not.toBeNull();
    expect(host.querySelector('canvas')).toBeNull();
    expect(host.querySelectorAll('button')).toHaveLength(0);
    expect(host.textContent).not.toContain('Ilustração genérica');
  });
});
