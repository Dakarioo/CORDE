import { Link } from 'react-router'
import { SITE } from '../app/site'
import { PageHead, Section } from '../components/ui'
import { MODE } from '../data/mode'

const LIBRARIES = [
  { name: 'React, React Router, React Three Fiber, Three.js', licence: 'MIT' },
  { name: 'D3 (échelles, tracés, calculs), Lucide (icônes)', licence: 'ISC' },
  { name: 'GSAP et ScrollTrigger', licence: 'licence standard gratuite de GreenSock' },
  { name: 'Manrope et IBM Plex Mono (polices)', licence: 'SIL Open Font License 1.1' },
] // prettier-ignore

export default function Legal() {
  return (
    <>
      <PageHead
        eyeline={['Mentions', 'Auteur, sources, licences']}
        title="Mentions et crédits"
        lead="Qui publie ce site, sur quoi il s’appuie et ce qu’il fait de vos données."
      />
      <Section title="Auteur et hébergeur">
        <dl className="legend-list">
          <div>
            <dt>Conception et développement</dt>
            <dd>
              <strong translate="no">{SITE.author}</strong>. Projet personnel, sans but commercial. Pour écrire à
              l’auteur : <a href={`${SITE.repository}/issues`}>ouvrir un message sur le dépôt GitHub</a>.
            </dd>
          </div>
          <div>
            <dt>Hébergement</dt>
            <dd>
              GitHub Pages, un service de GitHub, Inc., 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107,
              États-Unis.
            </dd>
          </div>
          <div>
            <dt>Code source</dt>
            <dd>
              Le site, le moteur de données et les rapports sont lisibles sur{' '}
              <a href={SITE.repository}>le dépôt du projet</a>.
            </dd>
          </div>
        </dl>
      </Section>
      <Section title="Données et droits" id="donnees">
        <dl className="legend-list">
          {MODE === 'demo' && (
            <div>
              <dt>Ce que montre ce site</dt>
              <dd>
                Un championnat simulé, daté de 2041 à 2043. Pilotes, écuries, circuits et chronos sont inventés, puis
                placés dans le domaine public (CC0 1.0). Aucun chiffre affiché ici ne décrit une course réelle.
              </dd>
            </div>
          )}
          <div>
            <dt>Sources réelles du moteur</dt>
            <dd>
              Sur le poste de l’auteur, le moteur analyse aussi des données de{' '}
              <a href="https://github.com/jolpica/jolpica-f1">jolpica-f1</a> et d’
              <a href="https://openf1.org">OpenF1</a>, toutes deux sous licence CC BY-NC-SA 4.0. Leur mise en ligne ici
              n’est pas confirmée par ces fournisseurs : elles restent donc hors du site.
            </dd>
          </div>
          <div>
            <dt>Marques</dt>
            <dd>
              CORDE n’a aucun lien avec la Formule 1, la FIA, une écurie ou un pilote. Les marques citées dans la
              documentation appartiennent à leurs propriétaires.
            </dd>
          </div>
        </dl>
      </Section>
      <Section title="Vie privée">
        <dl className="legend-list">
          <div>
            <dt>Aucun suivi</dt>
            <dd>
              Ni compte, ni cookie, ni mesure d’audience, ni service extérieur. Le navigateur garde seulement la
              position de défilement de chaque page, le temps de l’onglet.
            </dd>
          </div>
          <div>
            <dt>Ce que voit l’hébergeur</dt>
            <dd>
              GitHub enregistre l’adresse IP des visiteurs pour des raisons de sécurité. Le détail figure dans{' '}
              <a href="https://docs.github.com/fr/site-policy/privacy-policies/github-general-privacy-statement">
                sa déclaration de confidentialité
              </a>
              .
            </dd>
          </div>
        </dl>
      </Section>
      <Section title="Crédits techniques">
        <dl className="legend-list">
          <div>
            <dt>Monoplace C–01</dt>
            <dd>
              Modèle original, construit par script dans Blender pour CORDE. Il ne reproduit aucune voiture réelle.
            </dd>
          </div>
          {LIBRARIES.map(({ name, licence }) => (
            <div key={name}>
              <dt>{name}</dt>
              <dd>{licence[0].toUpperCase() + licence.slice(1)}.</dd>
            </div>
          ))}
        </dl>
      </Section>
      <Section title="Accessibilité">
        <p className="note">
          Le site se parcourt au clavier, sans 3D et avec des animations réduites. Ses pages sont contrôlées par un
          outil automatique et à la main, sans audit de conformité par un tiers. Une difficulté ?{' '}
          <a href={`${SITE.repository}/issues`}>La signaler</a> aide à la corriger. Les définitions des indicateurs sont
          sur la page <Link to="/methode">Méthode</Link>.
        </p>
      </Section>
    </>
  )
}
