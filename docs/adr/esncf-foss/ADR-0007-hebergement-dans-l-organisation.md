---
adr: ADR-0007
slug: hebergement-dans-l-organisation
title: Un projet hébergé dans SNCFdevelopers respecte les règles de l'organisation
status: accepted
revision: 1
date: 2026-12-08
authors: [Tristan Rivoallan]
supersedes: []
check: test -z $(grep -L '^permissions:' .github/workflows/*.yml) && ! grep -rEl 'gh pr review|--approve' .github/workflows
instructions:
  - Ne crée jamais de dépôt, ne change jamais la visibilité d'un dépôt et ne publie jamais un projet : seuls les owners de l'organisation le font, après une demande de publication acceptée.
  - Ne compte pas sur une protection de branche, un ruleset ni un environnement à relecteurs sur un dépôt privé : le plan free de GitHub ne les offre pas. Mets le contrôle dans la CI.
  - Ne compte pas sur le secret scanning de GitHub pour un dépôt privé : il n'existe pas sur le plan free. Détecte les secrets avant le commit et dans la CI.
  - Déclare `permissions:` au niveau de chaque workflow, avec le minimum nécessaire, car la permission par défaut est `read`. N'écris aucun workflow qui approuve une pull request.
  - N'approuve ni ne fusionne une pull request, et ne sors pas de ton compte : agis avec l'identité propre de l'agent, jamais avec celle d'une personne.
  - Signe tes commits avec une clé SSH enregistrée comme clé de signature sur ton compte.
  - N'invite aucun collaborateur externe sur le dépôt sans l'accord de l'équipe de gouvernance, même si GitHub te le permet.
traits:
  esncf-foss:
    hosting:
      organization: SNCFdevelopers
      commit_signing: gpg
      workflow_permissions: read
---

# Un projet hébergé dans SNCFdevelopers respecte les règles de l'organisation

## Status

Accepted

Adoptée le 2026-12-08. Constaté : `hosting.organization: SNCFdevelopers` (remote `origin`) ; `hosting.workflow_permissions: read` (chaque fichier de `.github/workflows/` déclare `permissions:`, et aucun n'approuve une pull request : le `check` de cet ADR passe le 2026-12-08). Répondu le 2026-12-08 : `hosting.commit_signing: gpg`.

**Écart à porter dans la demande de publication.** Les commits de knock sont signés en GPG (`commit.gpgsign = true`, sans `gpg.format`), pas en SSH comme le demandent la décision 5 et la sixième consigne. Le trait porte la valeur réelle plutôt que la valeur attendue ; le comité dira si la signature GPG suffit ou si le passage à SSH est exigé.

## Context

**Un projet hébergé dans l'organisation GitHub `SNCFdevelopers` ne voit pas ses règles.** L'organisation héberge les travaux de n'importe quelle entité du groupe SNCF. e.SNCF Solutions y exerce la gouvernance, déléguée par la Direction Numérique Groupe, qui a mandat sur l'ensemble des entités IT du groupe. Les règles de l'organisation sont consignées dans le dépôt de gouvernance, que le projet n'a pas. Une équipe, ou l'agent d'IA qui travaille pour elle, conçoit donc sans savoir ce qui est autorisé, interdit ou impossible.

**Le plan GitHub de l'organisation est le plan free, et il limite ce que l'on peut imposer.** D'après la documentation de GitHub :

- Les environnements avec relecteurs obligatoires n'existent que pour les dépôts publics.
- Le secret scanning et la push protection des dépôts privés exigent la licence GitHub Secret Protection, qui s'ajoute à un plan GitHub Team ou Enterprise.
- La restriction « dépôts privés seulement » à la création, et celle de l'invitation de collaborateurs externes, exigent GitHub Enterprise Cloud.
- La protection de branche et les rulesets sur un dépôt privé ne sont pas disponibles. Cette dernière limite est indiquée de mémoire, à confirmer sur la grille tarifaire de GitHub.

**Une règle n'est pas toujours verrouillée.** L'organisation impose elle-même, par GitHub : la 2FA, la création et la suppression de dépôts réservées aux owners, le changement de visibilité réservé aux owners, et la permission `read` par défaut des workflows. Mais d'autres règles ne reposent que sur l'engagement des équipes : qui invite un collaborateur externe, qui signe ses commits, comment les secrets sont détectés. Pour celles-là, GitHub n'arrête personne, et seul le projet peut se contrôler.

**Les référentiels, et ce qu'ils valent.**

- **OSPS Baseline (OpenSSF)** : pratique communautaire. Elle demande des contrôles de sécurité minimaux sur les dépôts, avec une façon de les vérifier.
- **Politique open source de l'ANSSI** : exemple institutionnel. Elle sépare les règles que l'on impose de celles que l'on recommande.

## Decision

1. **Le projet connaît les règles de l'organisation qui l'héberge.** Il importe cet ADR, statue dessus, et ses agents reçoivent les consignes du champ `instructions`.
2. **Le projet applique les règles que GitHub ne verrouille pas.** Il contrôle lui-même celles que le plan free laisse sans garde-fou : permissions des workflows, absence d'approbation automatique de pull request, signature des commits, détection des secrets, invitation de collaborateurs.
3. **Chaque workflow déclare ses permissions.** Le projet écrit `permissions:` au niveau de chaque workflow, avec le minimum nécessaire. La permission par défaut de l'organisation est `read`.
4. **Aucun workflow n'approuve une pull request.**
5. **Les commits sont signés en SSH.** La clé de signature est enregistrée sur le compte de l'auteur, personne ou agent.
6. **Le projet ne crée pas de dépôt, ne change pas la visibilité d'un dépôt et ne publie pas.** Ces actes sont ceux des owners, après une demande de publication acceptée.
7. **Le projet est plus strict que l'organisation, jamais plus laxiste.** Un écart passe par une dérogation du comité de gouvernance.

**Traits.** Le projet remplit trois valeurs en statuant :

- `esncf-foss.hosting.organization` : l'organisation d'hébergement, `SNCFdevelopers`.
- `esncf-foss.hosting.commit_signing` : `ssh`.
- `esncf-foss.hosting.workflow_permissions` : `read`.

**Ce que `check` vérifie.** Que chaque workflow de `.github/workflows/` déclare `permissions:` au niveau racine, et qu'aucun ne contient `gh pr review` ni `--approve`. La signature des commits, la détection des secrets et l'invitation de collaborateurs ne se vérifient pas par une ligne de shell : elles passent par les consignes des agents et par le contrôle périodique de l'organisation.

## Consequences

### Positive

- Un agent d'IA connaît, dès l'import, ce qui est autorisé, interdit ou impossible dans l'organisation.
- Les règles que le plan free ne verrouille pas ont un contrôleur : le projet, par sa CI.
- Une limite du plan free est dite : un projet ne conçoit pas autour d'une protection qui n'existe pas.

### Negative

- Le texte des consignes copie des règles de l'organisation : il peut se périmer quand l'organisation change de plan ou de règle. Un changement passe par une nouvelle révision de cet ADR.
- Le `check` n'attrape que deux défauts, et laisse le reste à l'engagement des équipes.
- Un projet qui rejette cet ADR reste dans l'organisation sans en connaître les règles : le rejet exige un motif, que le comité lit.

### Neutral

- Si l'organisation passe à un plan payant, des limites tombent et certaines consignes deviennent fausses : l'ADR doit alors être révisé.

## Alternatives Considered

### Laisser chaque projet découvrir les limites de l'organisation

C'est la situation actuelle. Chaque équipe, et chaque agent, bute sur une limite à son tour, souvent après avoir conçu autour d'elle.

### Publier les ADR de l'organisation tels quels dans le track

Ils décident de réglages que le projet ne contrôle pas, comme le nombre d'owners ou la configuration de l'organisation. Un projet qui statuerait dessus pourrait rejeter « 2FA obligatoire », alors que c'est un réglage de l'organisation, pas du projet.

### Recopier les règles à la main dans l'`AGENTS.md` de chaque projet

Elles divergent dès la première modification, et rien ne les met à jour.

## References

- OSPS Baseline (OpenSSF) : <https://baseline.openssf.org/>
- Politique open source de l'ANSSI : <https://cyber.gouv.fr/actualites/lanssi-met-a-jour-sa-politique-open-source/>
- Documentation GitHub : environnements de déploiement, licences GitHub Secret Protection et GitHub Code Security, signature des commits avec une clé SSH.
