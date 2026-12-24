-- ============================================================================
-- Données de test I-Légale (développement uniquement).
-- Mot de passe de TOUS les comptes de test : Password123!   (hash bcrypt, converti en Argon2 à la 1re connexion)
-- Idempotent : peut être rejoué sans doublon (ON CONFLICT DO NOTHING).
-- Usage : voir le README à la racine (Mode d'emploi, §4)
-- Les embeddings sont laissés NULL : ils seront calculés à l'ingestion du corpus (S3).
-- ============================================================================
BEGIN;

-- 1. Utilisateurs : 2 clients, 1 juriste validé et listé, 1 juriste en attente de validation ---
--    (aucun admin : les administrateurs se créent avec `python -m scripts.create_admin`)
INSERT INTO users (id, email, hashed_password, full_name, role) VALUES
 ('11111111-1111-1111-1111-111111111111', 'sarah.client@example.com',  '$2b$12$O/gzo0rOIPoAihbmLkEHKOjR5GDZMm1M5uDKb1jf/i6KbiviOl7DK', 'Sarah Ben Ali',    'client'),
 ('22222222-2222-2222-2222-222222222222', 'karim.tpe@example.com',     '$2b$12$O/gzo0rOIPoAihbmLkEHKOjR5GDZMm1M5uDKb1jf/i6KbiviOl7DK', 'Karim Trabelsi',   'client'),
 ('33333333-3333-3333-3333-333333333333', 'maitre.dupont@example.com', '$2b$12$O/gzo0rOIPoAihbmLkEHKOjR5GDZMm1M5uDKb1jf/i6KbiviOl7DK', 'Me Claire Dupont', 'juriste'),
 ('44444444-4444-4444-4444-444444444444', 'maitre.martin@example.com', '$2b$12$O/gzo0rOIPoAihbmLkEHKOjR5GDZMm1M5uDKb1jf/i6KbiviOl7DK', 'Me Paul Martin',   'juriste')
ON CONFLICT DO NOTHING;

INSERT INTO lawyer_profiles (user_id, status, specialty, city, is_listed) VALUES
 ('33333333-3333-3333-3333-333333333333', 'approved', 'Droit social', 'Paris', TRUE),
 ('44444444-4444-4444-4444-444444444444', 'pending',  'Droit du travail', 'Lyon', FALSE)
ON CONFLICT (user_id) DO UPDATE SET specialty = EXCLUDED.specialty, city = EXCLUDED.city;

-- 2. Corpus légal (extraits fictifs, à remplacer par l'ingestion DILA en S3) --
INSERT INTO legal_articles (id, article_ref, section_title, content, legal_status, valid_from) VALUES
 ('aaaaaaa1-0000-0000-0000-000000000001', 'L1221-19', 'Période d''essai',
  'Le contrat à durée indéterminée peut comporter une période d''essai dont la durée maximale est de deux mois pour les ouvriers et les employés, trois mois pour les agents de maîtrise et les techniciens, quatre mois pour les cadres.',
  'en_vigueur', '2008-06-26'),
 ('aaaaaaa2-0000-0000-0000-000000000002', 'L1221-21', 'Renouvellement de la période d''essai',
  'La période d''essai peut être renouvelée une fois si un accord de branche étendu le prévoit.',
  'en_vigueur', '2008-06-26'),
 ('aaaaaaa3-0000-0000-0000-000000000003', 'L3121-27', 'Durée légale du travail',
  'La durée légale de travail effectif des salariés à temps complet est fixée à trente-cinq heures par semaine civile.',
  'en_vigueur', '2016-08-10'),
 ('aaaaaaa4-0000-0000-0000-000000000004', 'L1237-19', 'Ancienne rédaction (exemple d''article abrogé)',
  'Texte fictif d''un article abrogé, présent pour tester le filtre sur legal_status.',
  'abroge', '2008-06-26')
ON CONFLICT DO NOTHING;

-- 3. Contrats (content_hash calculé en SQL : SHA-256 du texte) ----------------
INSERT INTO contracts (id, user_id, title, source_type, file_name, file_path, content_hash, extracted_text) VALUES
 ('c0000001-0000-0000-0000-000000000001', '11111111-1111-1111-1111-111111111111',
  'CDI Développeur - Acme', 'pdf', 'cdi_acme.pdf', 'uploads/cdi_acme.pdf',
  encode(sha256(convert_to('Article 3. La période d''essai est fixée à huit mois. Article 5. La durée du travail est de 35 heures par semaine.', 'UTF8')), 'hex'),
  'Article 3. La période d''essai est fixée à huit mois. Article 5. La durée du travail est de 35 heures par semaine.'),
 ('c0000002-0000-0000-0000-000000000002', '22222222-2222-2222-2222-222222222222',
  'CDD Assistant - TPE Trabelsi', 'text', NULL, NULL,
  encode(sha256(convert_to('Article 2. La durée hebdomadaire de travail est de 35 heures.', 'UTF8')), 'hex'),
  'Article 2. La durée hebdomadaire de travail est de 35 heures.')
ON CONFLICT DO NOTHING;

-- 4. Analyses (une réussie en mode client, une réussie en mode pro) -----------
INSERT INTO analyses (id, contract_id, mode, status, global_risk_level, needs_professional,
                      llm_model, embedding_model, prompt_version, latency_ms, raw_output) VALUES
 ('a0000001-0000-0000-0000-000000000001', 'c0000001-0000-0000-0000-000000000001',
  'client', 'success', 'eleve', TRUE,
  'llama3.1:8b', 'bge-m3', 'v1', 8420,
  '{"mode":"client","global_risk_level":"eleve","needs_professional":true,"clauses":[{"clause_id":"c1","category":"periode_essai","status":"non_conforme","risk_level":"eleve"},{"clause_id":"c2","category":"duree_travail","status":"conforme","risk_level":"faible"}],"disclaimer":"Information juridique non contractuelle, ne remplace pas l''avis d''un professionnel."}'::jsonb),
 ('a0000002-0000-0000-0000-000000000002', 'c0000002-0000-0000-0000-000000000002',
  'pro', 'success', 'faible', FALSE,
  'llama3.1:8b', 'bge-m3', 'v1', 3150,
  '{"mode":"pro","global_risk_level":"faible","needs_professional":false,"clauses":[{"clause_id":"c1","category":"duree_travail","status":"conforme","risk_level":"faible"}]}'::jsonb)
ON CONFLICT DO NOTHING;

-- 5. Verdicts par clause -------------------------------------------------------
INSERT INTO clause_analyses (id, analysis_id, position, clause_text, category, status, risk_level,
                             explanation, suggested_correction, confidence_score) VALUES
 ('d0000001-0000-0000-0000-000000000001', 'a0000001-0000-0000-0000-000000000001', 1,
  'La période d''essai est fixée à huit mois.', 'periode_essai', 'non_conforme', 'eleve',
  'La durée dépasse le maximum légal de quatre mois, même pour un cadre.',
  'Ramener la durée à quatre mois au plus (cadre) ou à deux mois (employé).', 0.93),
 ('d0000002-0000-0000-0000-000000000002', 'a0000001-0000-0000-0000-000000000001', 2,
  'La durée du travail est de 35 heures par semaine.', 'duree_travail', 'conforme', 'faible',
  'La durée respecte la durée légale hebdomadaire.', NULL, 0.97),
 ('d0000003-0000-0000-0000-000000000003', 'a0000002-0000-0000-0000-000000000002', 1,
  'La durée hebdomadaire de travail est de 35 heures.', 'duree_travail', 'conforme', 'faible',
  'Conforme à la durée légale de 35 heures par semaine.', NULL, 0.95)
ON CONFLICT DO NOTHING;

-- 6. Citations : clause <-> articles du corpus ---------------------------------
INSERT INTO clause_sources (id, clause_analysis_id, article_id, extract, retrieval_score) VALUES
 ('e0000001-0000-0000-0000-000000000001', 'd0000001-0000-0000-0000-000000000001', 'aaaaaaa1-0000-0000-0000-000000000001',
  'dont la durée maximale est de deux mois pour les ouvriers et les employés, [...] quatre mois pour les cadres.', 0.88),
 ('e0000002-0000-0000-0000-000000000002', 'd0000001-0000-0000-0000-000000000001', 'aaaaaaa2-0000-0000-0000-000000000002',
  'La période d''essai peut être renouvelée une fois si un accord de branche étendu le prévoit.', 0.61),
 ('e0000003-0000-0000-0000-000000000003', 'd0000002-0000-0000-0000-000000000002', 'aaaaaaa3-0000-0000-0000-000000000003',
  'La durée légale de travail effectif [...] est fixée à trente-cinq heures par semaine civile.', 0.91),
 ('e0000004-0000-0000-0000-000000000004', 'd0000003-0000-0000-0000-000000000003', 'aaaaaaa3-0000-0000-0000-000000000003',
  'La durée légale de travail effectif [...] est fixée à trente-cinq heures par semaine civile.', 0.90)
ON CONFLICT DO NOTHING;

COMMIT;
