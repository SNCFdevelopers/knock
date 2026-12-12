---
adr: ADR-0005
slug: maintenance-et-vulnerabilites
title: Un projet publié a des mainteneurs nommés et une politique de vulnérabilités
status: accepted
revision: 1
date: 2026-12-09
authors: [Tristan Rivoallan]
supersedes: []
check: npx --no-install esncf-foss-check ADR-0005
instructions:
  - Tiens à jour dans `esncf-foss.maintenance.maintainers` la liste des identifiants GitHub des mainteneurs, deux au moins. Ne retire jamais un mainteneur sans en avoir un autre pour garder ce minimum.
  - Garde à la racine un `SECURITY.md` qui nomme le canal de signalement privé et le délai de première réponse. N'invite jamais à signaler une vulnérabilité dans une issue publique.
  - Tiens un workflow planifié qui vérifie ces règles au moins tous les 90 jours, avec un jeton en lecture seule, et qui ouvre une issue quand un point échoue. Ne le désactive jamais pour faire taire une alerte.
  - Corrige une vulnérabilité critique dans le délai que déclare `esncf-foss.vulnerabilities.critical_fix_days`, à compter de sa prise en compte. Si la correction n'est pas possible dans ce délai, ouvre une dérogation avant l'échéance au lieu de la laisser passer.
traits:
  esncf-foss:
    maintenance:
      maintainers: [trivoallan, flbla]
    vulnerabilities:
      critical_fix_days: 30
---

# Un projet publié a des mainteneurs nommés et une politique de vulnérabilités

## Status

Accepted

Adoptée le 2026-12-09. Répondu le 2026-12-09 : `maintenance.maintainers: [trivoallan, flbla]`. Constaté : `vulnerabilities.critical_fix_days: 30` (`SECURITY.md` : signalement privé de GitHub, première réponse sous 5 jours ouvrés, correction d'une vulnérabilité `CRITICAL` sous 30 jours, avis de sécurité publié).

**Écarts à porter dans la demande de publication.**

- **Le second mainteneur n'est pas encore actif.** flbla a les droits d'administration sur le dépôt, mais aucune action sur knock dans les 90 derniers jours (règle 2) : le `check` de cet ADR échoue pour cette raison le 2026-12-09.
- **Aucun workflow planifié ne vérifie ces règles** (troisième consigne).
- **Le signalement privé n'est pas vérifiable tant que le dépôt est privé** : l'API de GitHub répond 404. La décision demande de le valider avant de statuer.

## Context

**Un projet publié sans mainteneur nommé n'a personne à qui s'adresser.** Aujourd'hui, un outil publié par e.SNCF Solutions peut n'avoir qu'une personne derrière lui, ou plus personne le jour où elle change de poste. Un utilisateur externe ne sait pas qui répond d'une issue ou d'une faille, et le comité de gouvernance ne sait pas qui est responsable de ce qui porte le nom de l'entreprise.

**Sans canal privé, une faille se signale en public.** Quand rien n'indique où signaler une vulnérabilité, la personne qui la trouve ouvre une issue publique, ou se tait. Dans les deux cas, la faille est connue avant d'être corrigée, ou jamais corrigée.

**Sans délai, « critique » ne veut rien dire.** Une vulnérabilité critique corrigeable qui attend n'importe quelle durée n'est pas traitée : elle est seulement ouverte. Un délai fixé d'avance rend la règle contrôlable.

**Les référentiels, et ce qu'ils valent.**

- **CRA, règlement (UE) 2024/2847** : obligation légale. Il demande au fabricant de traiter les vulnérabilités de son produit et de mettre en place une politique de divulgation coordonnée, avec un point de contact. Son application à nos outils publiés relève d'un autre ADR du track et du juridique.
- **ISO/IEC 29147:2018 (divulgation des vulnérabilités)** : norme. Elle décrit comment recevoir les signalements de l'extérieur et comment publier un avis.
- **ISO/IEC 30111:2019 (traitement des vulnérabilités)** : norme. Elle décrit comment instruire, corriger et clore un signalement en interne.
- **Guide de divulgation coordonnée de l'OpenSSF** : pratique communautaire. Il propose un modèle de `SECURITY.md` et un déroulé du signalement privé à la correction.
- **CHAOSS, Starter Project Health** : pratique communautaire. Ce modèle de métriques de santé d'un projet compte le nombre de mainteneurs actifs et le délai de réponse parmi ses indicateurs.
- **OSPO Book, chapitre sécurité (TODO Group)** : pratique communautaire. Il recommande une politique de sécurité publiée et un responsable désigné pour chaque projet ouvert.

## Decision

Les traits `esncf-foss.maintenance.maintainers` et `esncf-foss.vulnerabilities.critical_fix_days` portent ce que le projet déclare. Les consignes du champ `instructions` portent les règles qu'un agent applique : le corps les nomme sans les répéter.

**Mainteneurs.**

1. Le projet nomme **au moins 2 mainteneurs** (première consigne), chacun une personne de l'organisation avec un compte personnel. **Un seul ne suffit pas**, même à titre provisoire : un projet qui tombe à un mainteneur nomme le second avant sa prochaine release, ou ouvre une dérogation.
2. **Un mainteneur est actif** s'il a fait une action sur le projet dans les 90 derniers jours : un commit, la revue d'une pull request ou une réponse à une issue.

**Politique de vulnérabilités.**

3. Le **`SECURITY.md`** (deuxième consigne) renvoie au signalement privé de vulnérabilités de GitHub (« private vulnerability reporting »), activé sur le dépôt.
4. Est **critique** une vulnérabilité de sévérité `CRITICAL` dans l'avis qui la décrit (échelle CVSS). Le délai du trait, **30 jours** au plus, court à partir de sa prise en compte et ne vaut que si un correctif est possible (quatrième consigne). Le comité de gouvernance accorde la dérogation.
5. Le projet **publie un avis de sécurité** quand il corrige une vulnérabilité signalée de l'extérieur.

**Contrôle.** Le workflow planifié de la troisième consigne lance `esncf-foss-check ADR-0005`, qui porte la liste des contrôles.

**À valider avant de statuer** : que le plan GitHub de l'organisation offre le signalement privé sur un dépôt privé, et le jeton en lecture seule du workflow.

## Consequences

### Positive

- Un utilisateur sait à qui signaler une faille et dans quel délai on lui répond.
- Le comité de gouvernance sait qui répond de chaque projet publié.
- Un projet dont le seul mainteneur part est repéré avant qu'il ne soit abandonné.
- Le délai de 30 jours se contrôle sans interprétation.

### Negative

- Deux mainteneurs sont un coût pour une équipe d'une personne : la règle peut retarder une publication.
- Le délai de 30 jours engage l'équipe même quand un correctif amont tarde : la dérogation est alors la seule issue.
- Chaque projet doit écrire et maintenir un workflow planifié, avec un jeton en lecture seule, qui lance le check livré par le track.
- Un workflow planifié s'arrête sans bruit si le dépôt reste inactif longtemps : un projet en sommeil n'est alors plus contrôlé.
- Le check demande `gh` et un jeton : sans eux, il échoue en nommant ce qui manque.

### Neutral

- Un projet non publié n'est pas concerné.
- La règle ne dit pas comment un projet détecte les vulnérabilités de ses dépendances : la règle sur le SBOM des releases fournit la liste des composants.

## Alternatives Considered

### Un seul mainteneur nommé

C'est le minimum, et il ne bloque aucune équipe. Il laisse pourtant un bus factor de 1 sur un projet qui porte le nom de l'entreprise.

### Un délai selon la sévérité (critique, haute, moyenne)

Elle serait plus complète, mais chaque palier ouvre un débat sur la classification. Elle reste possible dans une révision, quand un projet aura tenu le seuil des critiques.

### Un délai plus court (7 ou 14 jours)

Il suit les pratiques des projets très exposés, mais il fait de la dérogation la règle pour des équipes de petite taille. Les 30 jours sont ceux de l'issue d'origine.

### Une adresse e-mail de sécurité

Elle marche partout, mais elle se perd quand la personne part et ne trace rien. Le signalement privé de GitHub garde l'échange sur le dépôt.

### Une relecture manuelle tous les 90 jours

Les mainteneurs relisent eux-mêmes la liste et le `SECURITY.md`. Elle ne demande aucun outil, mais elle repose sur la bonne volonté : une relecture oubliée ne laisse aucune trace. Écartée au profit d'un workflow planifié qui ouvre une issue.

### Pas de relecture périodique

Elle supprime la charge, mais la liste des mainteneurs vieillit sans que personne le voie. Le délai de 90 jours est celui de l'issue d'origine.

## References

- Règlement (UE) 2024/2847 (Cyber Resilience Act), obligation légale.
- ISO/IEC 29147:2018, norme.
- ISO/IEC 30111:2019, norme.
- [Guide de divulgation coordonnée des vulnérabilités de l'OpenSSF](https://github.com/ossf/oss-vulnerability-guide), pratique communautaire.
- [CHAOSS, Starter Project Health](https://chaoss.community/kb/metrics-model-starter-project-health/), pratique communautaire.
- [OSPO Book](https://github.com/todogroup/ospo-book) (TODO Group), chapitre sécurité, pratique communautaire.
- Issue [#8](https://github.com/SNCFdevelopers/gouvernance/issues/8).
