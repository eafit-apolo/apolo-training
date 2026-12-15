import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TitleStrategy, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { problemasDeAccesibilidad } from '../../../testing/axe';
import { ContenidoApiDePrueba, contenidoDePrueba } from '../../../testing/contenido';
import { ANA, entrarComo } from '../../../testing/sesion';
import { traduccionesDePrueba } from '../../../testing/transloco';
import { opcionesRouter } from '../../app.config';
import { routes } from '../../app.routes';
import { IdiomaService } from '../../core/i18n/idioma';
import { TituloTraducido } from '../../core/i18n/titulo';

/**
 * El curso solo está en español hasta la fase 2 (content/en/). Con la
 * interfaz en inglés, el catálogo, el curso y el módulo lo avisan y marcan sus
 * títulos con lang="es", como ya hacían la lección y Mi progreso (F-09). El
 * doble de la API responde `fallback` en inglés, como la API real.
 */
describe('Contenido sin traducir con la interfaz en inglés (F-09)', () => {
  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      imports: [traduccionesDePrueba()],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideRouter(routes, ...opcionesRouter),
        contenidoDePrueba(),
        { provide: TitleStrategy, useClass: TituloTraducido },
      ],
    });
    // Ana va en el módulo 5.
    entrarComo(ANA);
  });

  async function abrir(url: string, idioma: 'es' | 'en' = 'en'): Promise<HTMLElement> {
    await TestBed.inject(IdiomaService).cambiar(idioma);
    const harness = await RouterTestingHarness.create(url);
    return harness.routeNativeElement as HTMLElement;
  }

  const aviso = (raiz: HTMLElement) => raiz.querySelector('at-sin-traduccion')?.textContent?.trim();
  const AVISO =
    "This course isn't available in English yet, so its titles and texts are shown in Spanish.";

  it('el catálogo avisa y marca el curso y «Continuar» como español', async () => {
    const raiz = await abrir('/cursos');

    expect(aviso(raiz)).toBe(AVISO);
    expect(raiz.querySelector('.cursos h3 a')?.getAttribute('lang')).toBe('es');
    expect(raiz.querySelector('.cursos .descripcion')?.getAttribute('lang')).toBe('es');
    const seguir = [...raiz.querySelectorAll('.seguir-leccion span[lang="es"]')];
    expect(seguir.map((s) => s.textContent?.trim())).toEqual([
      'Trabajos con Slurm',
      'Tu primer trabajo con Slurm',
    ]);
    expect(raiz.querySelector('.seguir-modulo')?.textContent?.replace(/\s+/g, ' ').trim()).toBe(
      'Module 5 · Trabajos con Slurm',
    );
  });

  it('la página del curso avisa y marca el título y cada módulo', async () => {
    const raiz = await abrir('/cursos/induccion');

    expect(aviso(raiz)).toBe(AVISO);
    expect(raiz.querySelector('h1')?.getAttribute('lang')).toBe('es');
    expect(raiz.querySelector('p.descripcion')?.getAttribute('lang')).toBe('es');
    const tarjetas = raiz.querySelectorAll('at-tarjeta-modulo');
    const marcadas = raiz.querySelectorAll('at-tarjeta-modulo h3 span[lang="es"]');
    expect(tarjetas.length).toBeGreaterThan(0);
    expect(marcadas.length).toBe(tarjetas.length);
  });

  it('el módulo avisa y marca su título, su resumen, sus lecciones y la barra lateral', async () => {
    const raiz = await abrir('/cursos/induccion/m05');

    expect(aviso(raiz)).toBe(AVISO);
    const h1 = raiz.querySelector('h1');
    expect(h1?.textContent?.replace(/\s+/g, ' ').trim()).toBe('Module 5 · Trabajos con Slurm');
    expect(h1?.querySelector('span[lang="es"]')?.textContent?.trim()).toBe('Trabajos con Slurm');
    expect(raiz.querySelector('p.resumen')?.getAttribute('lang')).toBe('es');
    const lecciones = [...raiz.querySelectorAll('at-modulo ol.lecciones > li > a')];
    expect(lecciones.length).toBeGreaterThan(0);
    expect(lecciones.every((a) => a.getAttribute('lang') === 'es')).toBe(true);
    expect(raiz.querySelector('at-barra-lateral .curso a')?.getAttribute('lang')).toBe('es');
    expect(await problemasDeAccesibilidad(raiz)).toEqual([]);
  });

  it.each(['/cursos', '/cursos/induccion', '/cursos/induccion/m05'])(
    'en español %s no tiene aviso ni lang en los títulos',
    async (url) => {
      const raiz = await abrir(url, 'es');

      expect(raiz.querySelector('at-sin-traduccion')).toBeNull();
      expect(raiz.querySelector('main [lang]')).toBeNull();
    },
  );

  it('sin cursos publicados, el catálogo lo dice', async () => {
    vi.spyOn(TestBed.inject(ContenidoApiDePrueba), 'cursos').mockResolvedValue([]);

    const raiz = await abrir('/cursos', 'es');

    expect(raiz.querySelector('p.vacio')?.textContent?.trim()).toBe(
      'Todavía no hay cursos publicados.',
    );
    expect(raiz.querySelector('at-sin-traduccion')).toBeNull();
  });

  it('si la API falla, sale el error y no «no hay cursos»', async () => {
    vi.spyOn(TestBed.inject(ContenidoApiDePrueba), 'cursos').mockRejectedValue(
      new Error('sin red'),
    );
    vi.spyOn(console, 'error').mockImplementation(() => undefined);

    const raiz = await abrir('/cursos', 'es');

    expect(raiz.querySelector('p.vacio')).toBeNull();
    expect(raiz.querySelector('p.error')).not.toBeNull();
  });
});
