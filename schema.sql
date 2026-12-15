CREATE TABLE discussion(
    id_disc TEXT PRIMARY KEY,
    url_disc TEXT NOT NULL UNIQUE,
    titre_disc  TEXT NOT NULL,
    titre_disc_long TEXT,
    nb_parties INT,
    com_seance TEXT NOT NULL,
    lecture TEXT,
    last_hash TEXT NOT NULL,
    lien_note TEXT DEFAULT '',
    lien_dossier TEXT DEFAULT '',
    url_txt TEXT,
    is_active INT DEFAULT 1
);

CREATE TABLE articles(
    id_disc TEXT REFERENCES discussion(id_disc) ON DELETE CASCADE,
    id_article TEXT PRIMARY KEY,
    rank_in_texte INT,
    article TEXT,
    lien_article TEXT,
    abrev TEXT, 
    is_active INT
);

CREATE TABLE parties(
    id_partie TEXT PRIMARY KEY,
    id_disc TEXT NOT NULL REFERENCES discussion(id_disc) ON DELETE CASCADE,
    titre_partie TEXT NOT NULL,
    ordre_partie INT NOT NULL,
    is_active INT DEFAULT 1
);

CREATE TABLE blocs(
    id_bloc TEXT PRIMARY KEY,
    id_partie TEXT REFERENCES parties(id_partie) ON DELETE CASCADE,
    id_article TEXT REFERENCES articles(id_article) ON DELETE CASCADE,
    is_artificiel INT,
    occur INT,
    rank_bloc INT NOT NULL,
    is_last INT,
    is_active INT DEFAULT 1,
    page INT
);

CREATE TABLE amdts(
    id_amdt TEXT PRIMARY KEY,
    id_bloc TEXT NOT NULL REFERENCES blocs(id_bloc) ON DELETE CASCADE,     
    amdt TEXT NOT NULL,
    is_ss_amdt TEXT NOT NULL,
    lien_amdt TEXT,
    auteur TEXT,
    url_senateur TEXT,
    sort TEXT DEFAULT 'NA',
    is_active INT
);

CREATE TABLE ordre_examen(
    id_amdt TEXT PRIMARY KEY REFERENCES amdts(id_amdt) ON DELETE CASCADE,
    ordre_examen INT NOT NULL
);



CREATE TABLE avis(
    id_amdt TEXT PRIMARY KEY REFERENCES amdts(id_amdt) ON DELETE CASCADE,
    avis_gouv TEXT DEFAULT 'NA',
    avis_com TEXT DEFAULT 'NA'
);

CREATE TABLE remplissage_ap_amdt(
    id_amdt TEXT PRIMARY KEY REFERENCES amdts(id_amdt) ON DELETE CASCADE,
    objet TEXT NULL,
    com TEXT NULL,
    proposition_vote_amdt TEXT
);

CREATE TABLE remplissage_ap_article(
    id_article TEXT PRIMARY KEY REFERENCES articles(id_article) ON DELETE CASCADE,
    resume_article TEXT,
    proposition_vote_article TEXT
);

CREATE TABLE senateurs(
    url TEXT PRIMARY KEY UNIQUE,
    nom_groupe TEXT,
    civilite TEXT NOT NULL,
    nom TEXT NOT NULL,
    prenom TEXT NOT NULL,
    groupe TEXT NOT NULL
);