<!-- ontrack:begin -->
## Project instructions (ontrack)

When asked to review, rule on or supersede an ADR, run `npx -p @trivoallan/ontrack ontrack review [adr]` and follow its output. When asked to record a new decision, run `npx -p @trivoallan/ontrack ontrack decide` and follow its output. Before pushing, run `npx -p @trivoallan/ontrack ontrack check` and fix what it reports.

### Un projet publié choisit sa licence dans une liste fermée (esncf-foss/ADR-0002-choix-licence)

```yaml
esncf-foss:
  license:
    spdx: Apache-2.0
```

- Déclare dans `license` du manifeste racine un identifiant SPDX de la liste de cet ADR, et jamais une expression qui en sort.
- Si la licence voulue est du second niveau ou hors liste, ouvre la demande d'avis du juridique avant de publier, et cite-la dans la demande de publication.
- Avant d'ajouter une dépendance, lis sa licence : une licence à réciprocité qui n'est pas celle du projet va au juridique.

### Chaque release d'un projet publié porte son SBOM et sa provenance (esncf-foss/ADR-0004-sbom-a-chaque-release)

```yaml
esncf-foss:
  sbom:
    format: spdx
  provenance:
    build_level: 2
```

- Génère le SBOM dans le workflow qui publie la release, dans le format que déclare `esncf-foss.sbom.format`, et joins-le à la release GitHub sous le nom `<projet>-<version>.sbom.<extension>`. Ne le génère jamais à la main ni depuis un poste de travail.
- Atteste la provenance de chaque release dans ce même workflow, au niveau que déclare `esncf-foss.provenance.build_level`. Ne publie jamais une release sans l'un de ces deux artefacts.
- Ne modifie ni ne supprime le SBOM d'une release publiée : si une erreur le justifie, publie une nouvelle version.

### Un projet publié a des mainteneurs nommés et une politique de vulnérabilités (esncf-foss/ADR-0005-maintenance-et-vulnerabilites)

```yaml
esncf-foss:
  maintenance:
    maintainers: [trivoallan, flbla]
  vulnerabilities:
    critical_fix_days: 30
```

- Tiens à jour dans `esncf-foss.maintenance.maintainers` la liste des identifiants GitHub des mainteneurs, deux au moins. Ne retire jamais un mainteneur sans en avoir un autre pour garder ce minimum.
- Garde à la racine un `SECURITY.md` qui nomme le canal de signalement privé et le délai de première réponse. N'invite jamais à signaler une vulnérabilité dans une issue publique.
- Tiens un workflow planifié qui vérifie ces règles au moins tous les 90 jours, avec un jeton en lecture seule, et qui ouvre une issue quand un point échoue. Ne le désactive jamais pour faire taire une alerte.
- Corrige une vulnérabilité critique dans le délai que déclare `esncf-foss.vulnerabilities.critical_fix_days`, à compter de sa prise en compte. Si la correction n'est pas possible dans ce délai, ouvre une dérogation avant l'échéance au lieu de la laisser passer.

### Un projet hébergé dans SNCFdevelopers respecte les règles de l'organisation (esncf-foss/ADR-0007-hebergement-dans-l-organisation)

```yaml
esncf-foss:
  hosting:
    organization: SNCFdevelopers
    commit_signing: gpg
    workflow_permissions: read
```

- Ne crée jamais de dépôt, ne change jamais la visibilité d'un dépôt et ne publie jamais un projet : seuls les owners de l'organisation le font, après une demande de publication acceptée.
- Ne compte pas sur une protection de branche, un ruleset ni un environnement à relecteurs sur un dépôt privé : le plan free de GitHub ne les offre pas. Mets le contrôle dans la CI.
- Ne compte pas sur le secret scanning de GitHub pour un dépôt privé : il n'existe pas sur le plan free. Détecte les secrets avant le commit et dans la CI.
- Déclare `permissions:` au niveau de chaque workflow, avec le minimum nécessaire, car la permission par défaut est `read`. N'écris aucun workflow qui approuve une pull request.
- N'approuve ni ne fusionne une pull request, et ne sors pas de ton compte : agis avec l'identité propre de l'agent, jamais avec celle d'une personne.
- Signe tes commits avec une clé SSH enregistrée comme clé de signature sur ton compte.
- N'invite aucun collaborateur externe sur le dépôt sans l'accord de l'équipe de gouvernance, même si GitHub te le permet.

### Record architecture decisions (local/SDR-0001-record-architecture-decisions)

```yaml
record-architecture-decisions:
    format: MADR
    limit: 500
```

### Localization (local/SDR-0002-localization)

```yaml
localization:
  language:
    code:
    comments:
    commits:
    default: anglais
    documentation:
```

### Software Architecture (local/SDR-0003-architecture)

```yaml
architecture:
  pattern: hexagonal
  document: ailleurs
```

### Languages (local/SDR-0004-languages)

```yaml
languages:
  main:
    name: Python
```

### Validation (local/SDR-0005-validation)

```yaml
validation:
  boundary: pydantic
  data_files: json-schema
```

### Commits (local/SDR-0006-commits)

```yaml
commits:
  scopes: [domain, ports, adapters, cli, config, errors, image, ci, deps, docs, tests, deploy, architecture, roadmap]
  tool: commitlint
```

### Tests (local/SDR-0007-tests)

```yaml
tests:
  coverage_target: 90
```

### Documentation (local/SDR-0008-documentation)

```yaml
docs:
  tool: aucun
  root: docs/
  audience: public
```

### Branching (local/SDR-0009-branching)

```yaml
branching:
  model: github-flow
  merge: squash
  prefixes: [feat, fix, docs, chore, ci, build]
```

### Forge and continuous integration (local/SDR-0010-forge-and-ci)

```yaml
forge:
  vendor: github
  gate: bloquante
```

### Delivery (local/SDR-0011-delivery)

```yaml
hosting:
  offer: caas
delivery:
  environments: [{name: ghcr, trigger: tag}]
  release_tool: release-please
  registry: ghcr.io/trivoallan/knock
deployment:
  manifests: aucun
```

<!-- ontrack:end -->
