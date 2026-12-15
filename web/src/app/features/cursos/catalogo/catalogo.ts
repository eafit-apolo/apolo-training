import { NgOptimizedImage } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { RouterLink } from '@angular/router';
import { TranslocoPipe } from '@jsverse/transloco';
import { SesionService } from '../../../core/sesion/sesion';
import { Icono } from '../../../shared/icono';
import { plural } from '../../../shared/plural';
import { SinTraduccion } from '../../../shared/sin-traduccion';
import { rutaLeccion } from '../datos/armar';
import { CatalogoService } from '../datos/catalogo';

/** Pantalla 02 (arriba): saludo, perfil, «Continuar» y la lista de cursos. */
@Component({
  selector: 'at-catalogo',
  imports: [
    NgOptimizedImage,
    MatButtonModule,
    MatProgressBarModule,
    RouterLink,
    TranslocoPipe,
    Icono,
    SinTraduccion,
  ],
  templateUrl: './catalogo.html',
  styleUrl: './catalogo.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Catalogo {
  protected readonly usuario = inject(SesionService).usuario;
  private readonly catalogo = inject(CatalogoService);
  protected readonly cursos = this.catalogo.cursos;
  protected readonly fallo = this.catalogo.error;
  protected readonly plural = plural;
  /** Algún curso sin traducir al idioma de la interfaz (F-09). */
  protected readonly sinTraduccion = computed(() => this.cursos().some((c) => c.sinTraduccion));

  /** El curso para «Continuar»: el primero sin terminar, o el primero si todos terminaron. */
  protected readonly actual = computed(() => {
    const cursos = this.cursos();
    return cursos.find((c) => c.continuar) ?? cursos[0];
  });

  protected readonly moduloContinuar = computed(() => {
    const curso = this.actual();
    return curso?.modulos.find((m) => m.id === curso.continuar?.modulo);
  });

  protected readonly rutaContinuar = computed(() => {
    const curso = this.actual();
    return curso?.continuar ? rutaLeccion(curso.id, curso.continuar) : null;
  });
}
