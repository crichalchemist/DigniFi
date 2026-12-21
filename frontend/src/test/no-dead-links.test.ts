// Every in-app link names a route the app serves, and each `?step=` names a wizard step (4i-ii,
// T5). The backend half is test_rule_fixes.py, which reads App.tsx the same way. No pattern
// reads a link written as `window.location.href =`, `location.assign(` or `location.replace(`.
import { describe, expect, it } from 'vitest';
import appSource from '../App.tsx?raw';
import dashboardSource from '../pages/FormDashboard.tsx?raw';
import { WIZARD_STEPS } from '../constants/wizardSteps';

// Vite 7's glob form. No typecheck reads this file, so the first assertion below (the glob read
// App.tsx and a page) is what proves the form works.
const SOURCES = Object.fromEntries(
  Object.entries(
    import.meta.glob<string>('../**/*.{ts,tsx}', {
      query: '?raw',
      import: 'default',
      eager: true,
    })
  ).filter(
    ([key]) =>
      !key.includes('/__tests__/') &&
      !key.startsWith('../test/') &&
      !key.endsWith('.test.ts') &&
      !key.endsWith('.test.tsx')
  )
);

const STEP_KEYS = new Set<string>(WIZARD_STEPS.map((s) => s.key));

// A served route is a <Route> whose element is not a <Navigate>; prettier wraps a long one over
// several lines, so the patterns take any whitespace between a route's props.
const ROUTES = new Set<string>(
  [
    ...appSource.matchAll(
      /<Route\s+path="(\/[^":]*)"\s+element=\{<(?!Navigate\b|MeansTestRedirect\b)/g
    ),
  ].map((m) => m[1])
);
const REDIRECTS = new Map<string, string>([
  ...[
    ...appSource.matchAll(
      /<Route\s+path="([^"]+)"\s+element=\{<Navigate to="([^"]+)" replace \/>\}\s*\/>/g
    ),
  ].map((m): [string, string] => [m[1], m[2]]),
  // MeansTestRedirect is a <Navigate> to the Means test step that keeps `#line-43`
  ...[
    ...appSource.matchAll(/<Route\s+path="([^"]+)"\s+element=\{<MeansTestRedirect \/>\}\s*\/>/g),
  ].map((m): [string, string] => [m[1], '/intake?step=means_test']),
]);

// A template literal contributes its text up to the first `${`.
const LINK_PATTERNS: {
  name: string;
  pattern: RegExp;
  sentinel: [file: string, link: string] | null;
  floor: number;
}[] = [
  {
    name: 'navigate(',
    pattern: /navigate\(\s*['"`](\/[^'"`$]*)/g,
    sentinel: ['../pages/IntakeWizard.tsx', '/forms'],
    floor: 12, // the Form 122A-2 page's three navigates went with the page (DIG-623)
  },
  {
    name: 'to=',
    pattern: /\bto=\{?\s*['"`](\/[^'"`$]*)/g,
    sentinel: ['../components/common/AppHeader.tsx', '/intake'],
    floor: 19,
  },
  {
    name: 'href=',
    pattern: /href="(\/[^"]*)"/g,
    sentinel: ['../pages/RegisterPage.tsx', '/terms'],
    floor: 1,
  },
  {
    name: 'page:',
    pattern: /\bpage:\s*['"`](\/[^'"`$]*)/g,
    // No `page:` link is left in the app (a refusal's page is a PAGE_LINK_LABELS key, which no
    // pattern reads), so there is nothing to lose: a new one is still checked against the routes
    sentinel: null,
    floor: 0,
  },
  {
    name: 'to:',
    pattern: /\bto:\s*['"`](\/[^'"`$]*)/g,
    sentinel: ['../pages/FormDashboard.tsx', '/intake?step='],
    floor: 1,
  },
];

const linksIn = (source: string, pattern: RegExp) => [...source.matchAll(pattern)].map((m) => m[1]);

describe('no dead links', () => {
  it('every in-app link names a route the app serves', () => {
    expect(Object.keys(SOURCES)).toContain('../App.tsx');
    expect(Object.keys(SOURCES)).toContain('../pages/IntakeWizard.tsx');
    expect(ROUTES.size).toBeGreaterThanOrEqual(7);

    for (const { name, pattern, sentinel, floor } of LINK_PATTERNS) {
      const all: string[] = [];
      for (const [file, source] of Object.entries(SOURCES)) {
        for (const link of linksIn(source, pattern)) {
          all.push(link);
          const route = link.split(/[?#]/)[0];
          expect(ROUTES.has(route), `${name} in ${file}: ${link} is no served route`).toBe(true);
          const step = /\?step=(\w+)/.exec(link)?.[1];
          if (step !== undefined) {
            expect(STEP_KEYS.has(step), `${name} in ${file}: ${link} names no step`).toBe(true);
          }
        }
      }
      if (sentinel !== null) {
        expect(linksIn(SOURCES[sentinel[0]] ?? '', pattern), `${name} lost its sentinel`).toContain(
          sentinel[1]
        );
      }
      // A removed link lowers its pattern's floor on purpose; there is no total, so one
      // pattern's links can't stand in for another's.
      expect(all.length, `${name} found ${all.length} links`).toBeGreaterThanOrEqual(floor);
    }
  });

  it('the six forms with a destination each name a route and a step that exist', () => {
    const start = dashboardSource.indexOf('const answerPathOf');
    const end = dashboardSource.indexOf('\n  };', start);
    expect(start).toBeGreaterThan(-1);
    const body = dashboardSource.slice(start, end);
    const paths = new Set([...body.matchAll(/'(\/[^']*)'/g)].map((m) => m[1]));
    expect(paths).toEqual(
      new Set([
        '/intake?step=contracts',
        '/intake?step=filing_fee',
        '/intake?step=debts',
        '/intake?step=plans',
        '/intake?step=last_few_years_1',
        '/intake?step=means_test',
      ])
    );
    for (const path of paths) {
      expect(ROUTES.has(path.split('?')[0]), path).toBe(true);
      const step = /\?step=(\w+)/.exec(path)?.[1];
      if (step !== undefined) expect(STEP_KEYS.has(step), path).toBe(true);
    }
  });

  it('nothing links to a retired page, and its old links redirect to the forms dashboard', () => {
    const retired = /['"`]\/(ask|sofa)/;
    for (const [file, source] of Object.entries(SOURCES)) {
      if (file === '../App.tsx') continue;
      expect(retired.test(source), `${file} names a retired page`).toBe(false);
    }
    const lines = appSource.split('\n').map((l) => l.trim());
    // Before the exact-lines check, so a restored page route fails here, in these words.
    const pageRoutes = [
      ...appSource.matchAll(/<Route path="\/(ask|sofa)[^"]*" element=\{<(?!Navigate\b)/g),
    ].map((m) => m[0]);
    expect(pageRoutes, 'an /ask or /sofa route renders something other than a <Navigate>').toEqual(
      []
    );
    const I16 = '<Route path="/ask/:formType" element={<Navigate to="/forms" replace />} />';
    const I17 = '<Route path="/sofa" element={<Navigate to="/forms" replace />} />';
    expect(lines.filter((l) => /['"`]\/(ask|sofa)/.test(l))).toEqual([I16, I17]);
    const at = lines.indexOf(I16);
    expect(at, 'the /ask redirect line was not found verbatim').toBeGreaterThan(-1);
    expect(lines[at + 1]).toBe(I17);
    expect(appSource.indexOf('path="/fee-waiver"')).toBeLessThan(appSource.indexOf(I16));
    expect(REDIRECTS.get('/ask/:formType')).toBe('/forms');
    expect(REDIRECTS.get('/sofa')).toBe('/forms');
    // The Filing fee and Exempt property pages are wizard steps now (DIG-623): their old
    // addresses open the step, so no route renders either page
    expect(REDIRECTS.get('/filing-fee')).toBe('/intake?step=filing_fee');
    expect(REDIRECTS.get('/fee-waiver')).toBe('/intake?step=filing_fee');
    expect(REDIRECTS.get('/exemptions')).toBe('/intake?step=exemptions');
    expect(ROUTES.has('/filing-fee') || ROUTES.has('/exemptions')).toBe(false);
    // So is the Form 122A-2 page (DIG-623): its old address opens the Means test step, and
    // MeansTestRedirect keeps a `#line-43` on it
    expect(REDIRECTS.get('/means-test')).toBe('/intake?step=means_test');
    expect(ROUTES.has('/means-test')).toBe(false);
    expect(ROUTES.has('/sofa')).toBe(false);
  });

  it('every redirect lands on a page the app serves', () => {
    expect(REDIRECTS.size).toBeGreaterThanOrEqual(3);
    for (const [from, to] of REDIRECTS) {
      expect(ROUTES.has(to.split('?')[0]), `${from} redirects to ${to}`).toBe(true);
      const step = /\?step=(\w+)/.exec(to)?.[1];
      if (step !== undefined) expect(STEP_KEYS.has(step), `${from} redirects to ${to}`).toBe(true);
      expect(ROUTES.has(from), `${from} is both a route and a redirect`).toBe(false);
    }
  });

  it('every <Route> line is read whole, as a served route or a redirect', () => {
    const paths = appSource.match(/\bpath="/g)?.length ?? 0;
    expect(paths, 'a path= in App.tsx is read as neither; has a <Route> line wrapped?').toBe(
      ROUTES.size + REDIRECTS.size
    );
  });
});
