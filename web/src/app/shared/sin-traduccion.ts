import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { TranslocoPipe } from '@jsverse/transloco';
import { Icono } from './icono';

/**
 * Aviso de contenido sin traducir (F-09). El curso solo está en español hasta
 * que exista `content/en/` (fase 2): con la interfaz en inglés, sus títulos y
 * textos salen en español y la API lo dice con `fallback`. Quien lo usa marca
 * además esos textos con `lang="es"`, para que un lector de pantalla los lea en
 * español. Es el mismo aviso de la lección y de Mi progreso.
 */
@Component({
  selector: 'at-sin-traduccion',
  imports: [Icono, TranslocoPipe],
  template: `
    <p class="aviso" role="note">
      <at-icono nombre="traducir" />
      {{ clave() | transloco }}
    </p>
  `,
  styles: `
    .aviso {
      display: flex;
      align-items: center;
      gap: 8px;
      margin: 0 0 16px;
      padding: 8px 12px;
      border-left: 4px solid var(--mat-sys-tertiary);
      background: var(--mat-sys-surface-container);
      --at-icono: 20px;
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class SinTraduccion {
  /** La clave del texto del aviso. */
  readonly clave = input('cursos.sinTraduccion');
}
