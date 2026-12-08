---
adr: ADR-0002
slug: choix-licence
title: Un projet publié choisit sa licence dans une liste fermée
status: accepted
revision: 1
date: 2026-12-08
authors: [Tristan Rivoallan]
supersedes: []
check: # vide : la commande est nommée dans Decision, aucune ligne de shell ne la porte encore
instructions:
  - Déclare dans `license` du manifeste racine un identifiant SPDX de la liste de cet ADR, et jamais une expression qui en sort.
  - Si la licence voulue est du second niveau ou hors liste, ouvre la demande d'avis du juridique avant de publier, et cite-la dans la demande de publication.
  - Avant d'ajouter une dépendance, lis sa licence : une licence à réciprocité qui n'est pas celle du projet va au juridique.
traits:
  esncf-foss:
    license:
      spdx: Apache-2.0
---

# Un projet publié choisit sa licence dans une liste fermée

## Status

Accepted

Adoptée le 2026-12-08. Constaté : `license.spdx: Apache-2.0` (`LICENSE`, texte intégral de la licence Apache 2.0 ; `pyproject.toml`, `license = "Apache-2.0"`). La licence est du premier niveau : aucun avis du juridique n'est dû pour elle.

**Écart à porter dans la demande de publication.** L'image d'exécution de knock embarque `git`, sous `GPL-2.0-only`, une licence à réciprocité qui n'est pas celle du projet. knock l'appelle comme un programme distinct, sans lien : c'est de l'agrégation. La troisième consigne ne fait pas cette distinction, et elle est appliquée telle qu'écrite : une demande d'avis du juridique est ouverte, et la demande de publication la cite. Le SBOM de l'image 0.19.0 nomme aussi dix composants `GPL-2.0-only`, à faire relire avec elle.

## Context

**Un projet publié sans règle sur la licence est un risque juridique que personne n'a tranché.** Rien ne dit aujourd'hui sous quelle licence un projet d'e.SNCF Solutions peut être publié : `MIT`, `AGPL-3.0-or-later` ou une licence que le juridique n'a jamais vue. Une équipe qui veut publier ne sait donc pas quelle licence lui sera accordée, et le comité de gouvernance n'a pas de liste sur laquelle statuer.

**Les licences des dépendances sont un angle mort.** Une dépendance sous `AGPL-3.0-or-later` dans un projet sous `MIT` change ce que les utilisateurs peuvent faire du projet, et personne ne la vérifie. Cet ADR couvre aussi les licences des dépendances d'un projet publié.

**Les référentiels, et ce qu'ils valent.**

- **ISO/IEC 5230 (OpenChain)** : norme certifiable. Elle demande un processus documenté de conformité des licences, pas une liste de licences. Cet ADR en est une pièce.
- **Article D323-2-1 du CRPA** : exemple institutionnel. Il fixe, par décret, les licences que les administrations peuvent utiliser pour réutiliser leurs informations publiques, et la liste comprend 13 licences logicielles. e.SNCF Solutions, société anonyme, n'y est probablement pas soumise (à confirmer avec le juridique). La reprendre donne une liste fermée, publiée par l'État et défendable.
- **REUSE (FSFE)** : pratique communautaire. Elle déclare la licence et le copyright fichier par fichier, et `reuse lint` la vérifie.
- **Matrice de compatibilité d'OSADL** (Open Source Automation Development Lab) : pratique communautaire. Elle donne, pour 120 licences, un verdict de compatibilité par paire (`Yes`, `No`, `Same`, `Unknown`, `Check dependency`) et son explication. Elle traite la redistribution : elle ne dit rien de l'usage en service (AGPL) ni de la modification du composant, et ce n'est pas un avis juridique. L'état retenu est celui du 2026-10-22.

## Decision

Le trait `esncf-foss.license.spdx` porte l'identifiant SPDX que le projet déclare : sa valeur doit appartenir à la liste fermée ci-dessous.

**Licence sortante : la licence du projet publié.**

1. Le projet déclare **un seul identifiant SPDX** de la liste, dans `license` du manifeste racine (`package.json`, `pyproject.toml`) et dans un fichier `LICENSE` à la racine qui porte le texte intégral de la licence. Cet identifiant est la valeur du trait `esncf-foss.license.spdx`.
2. **Sans avis du juridique** : `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`, `CECILL-B`, `MIT`.
3. **Avec avis du juridique**, tracé dans la demande de publication : `CECILL-2.1`, `CECILL-C`, `GPL-3.0-or-later`, `LGPL-3.0-or-later`, `AGPL-3.0-or-later`, `MPL-2.0`, `EPL-2.0`, `EUPL-1.2`. Ces licences imposent une réciprocité : qui redistribue une version modifiée doit publier sa source sous la même licence.
4. **Toute licence hors de ces deux niveaux**, y compris une expression composée (`MIT OR Apache-2.0`) et une licence de données (`etalab-2.0`, `ODbL-1.0`), passe par l'avis du juridique. Le comité de gouvernance l'accorde ensuite sous forme de dérogation.
5. **Chaque fichier source porte sa licence et son copyright** selon REUSE, et `reuse lint` sort en 0.

**Licence entrante : celle d'une dépendance du projet publié.**

6. La compatibilité d'une dépendance avec la licence sortante se lit dans la **matrice d'OSADL** : la licence sortante est la ligne (`leading license`), la licence de la dépendance est la colonne.
7. Une dépendance dont la case vaut `Yes` ou `Same` est **acceptée** sans avis.
8. Une dépendance dont la case vaut `No` est **refusée**. Une dérogation du comité, après avis du juridique, reste possible.
9. Une dépendance dont la case vaut `Unknown` ou `Check dependency`, **sans licence déclarée**, ou dont la licence est **absente de la matrice** (c'est le cas de `CECILL-B`, `CECILL-2.1` et `CECILL-C`) va au juridique.
10. La source des dépendances est le **SBOM** que le projet produit à chaque release (ADR du track sur le SBOM) : les licences y sont des identifiants SPDX, comme dans la matrice.

**La commande qui vérifierait la règle** sur un projet publié, à écrire quand une règle l'exigera : comparer la licence déclarée (manifeste ou `LICENSE`) à la liste, puis lancer `reuse lint`, puis comparer les licences du SBOM à la matrice d'OSADL (règles 6 à 10). `check` reste vide d'ici là.

**À valider par le juridique avant que le projet qui importe le track ne statue** : le recours à la matrice d'OSADL comme source de compatibilité, et la place des licences de données.

## Consequences

### Positive

- Une équipe sait avant de publier si sa licence passe seule ou demande l'avis du juridique.
- Le comité de gouvernance statue sur une liste fermée et sourcée.
- Les licences entrantes ne sont plus un angle mort pour les projets publiés.

### Negative

- Les licences à réciprocité, dont `GPL-3.0-or-later` et `AGPL-3.0-or-later`, ralentissent la publication : chaque cas passe par le juridique.
- La matrice d'OSADL ne couvre pas les licences CeCILL, et elle ne dit rien de l'usage en service ni de la modification : ces cas vont au juridique.
- La matrice est une donnée publiée par un tiers : une nouvelle version peut changer un verdict, et l'ADR devra alors être révisé.
- La liste suit un décret : une évolution de D323-2-1 demandera une nouvelle révision de cet ADR.

### Neutral

- Un projet qui n'est pas publié n'est pas concerné : sa licence reste son affaire.

## Alternatives Considered

### Trois niveaux (permissives, copyleft faible, copyleft fort)

Copyleft faible (`MPL-2.0`, `LGPL-3.0-or-later`, `EPL-2.0`, `CECILL-C`) sans avis, copyleft fort avec avis. Elle évite des avis pour des licences peu risquées, mais demande au juridique de dire où passe la frontière avant même la première demande. Reprise possible dans une révision.

### Liste unique, sans niveau

Les 13 licences autorisées par défaut. Elle est plus simple, mais elle laisse publier sous `AGPL-3.0-or-later` sans que le juridique l'ait vu, alors que la réciprocité engage l'organisation.

### Matrice écrite à la main

Une table de compatibilité propre à l'ADR. Elle ne dépend de personne, mais elle demande de la maintenir et de la défendre face au juridique. Écartée au profit d'OSADL, qui publie les verdicts et leurs explications.

### Outil commercial de compatibilité (FOSSA)

Sa matrice ne couvre que 7 licences et la page est un support commercial. Elle reste un exemple utile de critères (mode de distribution, modification).

### Licence sortante seule

Elle laisse les licences entrantes à un ADR séparé. Le `check` serait plus court, mais le risque de la dépendance sous `AGPL-3.0-or-later` resterait entier.

### Refuser toute licence hors liste

Elle supprime l'avis du juridique pour les cas hors liste, mais elle bloque sans recours un projet dont la licence est légitime. L'avis du juridique et la dérogation du comité ouvrent ce recours.

## References

- ISO/IEC 5230:2020, [OpenChain](https://openchainproject.org/), norme certifiable.
- Article D323-2-1 du code des relations entre le public et l'administration (CRPA), exemple institutionnel, lu sur la page [Licences de data.gouv.fr](https://www.data.gouv.fr/pages/legal/licences) le 2026-12-04.
- [REUSE](https://reuse.software/) (FSFE), pratique communautaire.
- [Matrice de compatibilité d'OSADL](https://www.osadl.org/fileadmin/checklists/matrixseqexpl.json), pratique communautaire, état du 2026-10-22, lue le 2026-12-04.
- [SPDX license list](https://spdx.org/licenses/).
- Issue [#5](https://github.com/SNCFdevelopers/gouvernance/issues/5).
