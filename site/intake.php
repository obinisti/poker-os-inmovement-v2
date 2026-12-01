<?php
/**
 * Récepteur d'upload du formulaire de check-up (site/checkup.html et
 * site/fr/checkup.html) -- architecture 2026-09-02 (Playbook 2.15/6.4bis).
 *
 * Ce script ne fait QUE recevoir et stocker : il ne lance jamais le moteur
 * d'analyse lui-même, et n'envoie jamais rien au joueur. Olivier récupère
 * chaque soumission par FTP/SFTP, lance process_submission.py en local (ou
 * sur sa machine), relit le rapport généré, et c'est SEULEMENT après cette
 * relecture humaine qu'il publie le rapport et répond au joueur. C'est le
 * garde-fou explicitement choisi (pas d'automatisation complète tant que le
 * moteur n'a pas été validé sur de vraies mains de cash game).
 *
 * HYPOTHÈSE À VÉRIFIER SUR L'HÉBERGEMENT OVH : ce script suppose que PHP et
 * mail() sont disponibles sur le plan d'hébergement actuel (celui qui sert
 * déjà index.html en statique). Si mail() ne part pas (SPF/relais SMTP mal
 * configuré côté OVH), les soumissions restent quand même enregistrées sur
 * le disque -- seule la notification par e-mail échoue. À tester en réel
 * après déploiement, impossible à vérifier depuis cet environnement.
 */

// ---------------------------------------------------------------------------
// Configuration
// ---------------------------------------------------------------------------
$NOTIFY_EMAIL   = "hello@inmovmt.com";      // reçoit la notification de chaque soumission
$FROM_EMAIL      = "no-reply@inmovmt.com";   // expéditeur technique (pas l'email du joueur, pour éviter l'injection d'en-têtes)
$MAX_TOTAL_BYTES = 25 * 1024 * 1024;          // ~25 Mo au total, cf. hint affiché sur le formulaire
$ALLOWED_EXT     = ["txt", "zip"];

// Dossier de stockage des soumissions -- IMPORTANT : idéalement placé
// EN DEHORS du webroot public (ex. un niveau au-dessus de www/). Si le plan
// d'hébergement ne permet pas de sortir du webroot, ce chemin reste sous
// site/ mais protégé par le .htaccess écrit plus bas (deny all + no listing).
// À ajuster une fois le vrai chemin serveur connu.
$SUBMISSIONS_DIR = __DIR__ . "/private-uploads";

$ROOMS = ["winamax", "pokerstars", "ggpoker"];

// ---------------------------------------------------------------------------
// Utilitaires
// ---------------------------------------------------------------------------
function fail($message, $lang) {
    http_response_code(400);
    header("Content-Type: text/plain; charset=utf-8");
    echo ($lang === "FR" ? "Erreur : " : "Error: ") . $message . "\n";
    echo ($lang === "FR"
        ? "Reviens en arrière et corrige, ou écris directement à hello@inmovmt.com."
        : "Go back and fix this, or email hello@inmovmt.com directly.");
    exit;
}

function remove_partial_submission($directory) {
    if (!is_dir($directory)) {
        return;
    }
    foreach (scandir($directory) ?: [] as $entry) {
        if ($entry === "." || $entry === "..") {
            continue;
        }
        $path = $directory . DIRECTORY_SEPARATOR . $entry;
        if (is_file($path) || is_link($path)) {
            unlink($path);
        }
    }
    rmdir($directory);
}

function fail_upload($message, $lang, $directory) {
    remove_partial_submission($directory);
    fail($message, $lang);
}

function clean_line($value) {
    // Empêche toute injection d'en-tête (CR/LF) dans les champs qui pourraient
    // finir dans un e-mail -- même si on n'utilise pas ces champs comme
    // en-têtes ici, mieux vaut nettoyer systématiquement.
    return trim(str_replace(["\r", "\n"], " ", (string) $value));
}

function random_token() {
    // 10 octets -> 20 caractères hexadécimaux, non-devinable, url-safe par
    // construction (pas besoin d'urlencode). Équivalent du token Python
    // (secrets.token_urlsafe) utilisé côté build_report.py.
    return bin2hex(random_bytes(10));
}

// ---------------------------------------------------------------------------
// 1. Validation de base
// ---------------------------------------------------------------------------
if ($_SERVER["REQUEST_METHOD"] !== "POST") {
    http_response_code(405);
    echo "Method not allowed.";
    exit;
}

$lang = ($_POST["language"] ?? "EN") === "FR" ? "FR" : "EN";
$eligibility = $_POST["eligibility"] ?? "";
$content_length = (int) ($_SERVER["CONTENT_LENGTH"] ?? 0);
if ($content_length > $MAX_TOTAL_BYTES + 1024 * 1024 || (empty($_POST) && $content_length > 0)) {
    fail($lang === "FR"
        ? "la requête dépasse la limite de 25 Mo ou le serveur n'a pas pu la recevoir."
        : "the request exceeds the 25 MB limit or the server could not receive it.", $lang);
}

// Cas "no" (ou soumission sans fichier / sans champs requis, si le
// JavaScript côté client n'a pas empêché l'envoi) : on traite ça comme un
// simple signal de liste d'attente, pas comme une vraie demande de check-up.
$is_waitlist_only = ($eligibility === "no") || empty($_FILES["hh_files"]["name"][0] ?? "");

$prenom = clean_line($_POST["prenom"] ?? "");
$email  = clean_line($_POST["email"] ?? "");
$hero   = clean_line($_POST["hero"] ?? "");
$room   = clean_line($_POST["room"] ?? "");

if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
    fail($lang === "FR" ? "adresse e-mail invalide." : "invalid email address.", $lang);
}

if (!$is_waitlist_only) {
    if ($prenom === "" || $hero === "" || !in_array($room, $ROOMS, true)) {
        fail($lang === "FR"
            ? "des champs obligatoires (prénom, pseudo dans les mains, ou salle) sont manquants ou invalides."
            : "required fields (first name, hero name, or room) are missing or invalid.", $lang);
    }
    if (empty($_POST["consent"] ?? "")) {
        fail($lang === "FR" ? "la case de consentement doit être cochée." : "the consent checkbox must be checked.", $lang);
    }
}

// ---------------------------------------------------------------------------
// 2. Création du dossier de soumission
// ---------------------------------------------------------------------------
if (!is_dir($SUBMISSIONS_DIR)) {
    if (!mkdir($SUBMISSIONS_DIR, 0750, true) && !is_dir($SUBMISSIONS_DIR)) {
        fail($lang === "FR" ? "le stockage des soumissions est indisponible." : "submission storage is unavailable.", $lang);
    }
    // Défense en profondeur : bloque l'accès HTTP direct + désactive
    // l'exécution de script dans ce dossier (Apache 2.4+ ; les anciennes
    // directives "Deny from all" sont laissées en commentaire pour Apache <2.4).
    file_put_contents($SUBMISSIONS_DIR . "/.htaccess",
        "Require all denied\n" .
        "# Apache < 2.4 : décommenter la ligne suivante si besoin\n" .
        "# Deny from all\n" .
        "php_flag engine off\n" .
        "RemoveHandler .php .phtml .php3 .php4 .php5\n"
    );
    file_put_contents($SUBMISSIONS_DIR . "/index.html", "");
}

$token = random_token();
$dir = $SUBMISSIONS_DIR . "/" . $token;
if (!mkdir($dir, 0750, true)) {
    fail($lang === "FR" ? "impossible de créer le dossier de soumission." : "could not create the submission folder.", $lang);
}

// ---------------------------------------------------------------------------
// 3. Sauvegarde des fichiers de hand history (si présents)
// ---------------------------------------------------------------------------
$saved_files = [];
$total_bytes = 0;

if (!$is_waitlist_only && !empty($_FILES["hh_files"]["name"][0] ?? "")) {
    if (!is_array($_FILES["hh_files"]["name"]) || !is_array($_FILES["hh_files"]["error"])
        || !is_array($_FILES["hh_files"]["size"]) || !is_array($_FILES["hh_files"]["tmp_name"])) {
        fail_upload($lang === "FR" ? "format de fichiers invalide." : "invalid file upload format.", $lang, $dir);
    }
    $count = count($_FILES["hh_files"]["name"]);
    for ($i = 0; $i < $count; $i++) {
        if ($_FILES["hh_files"]["error"][$i] !== UPLOAD_ERR_OK) {
            fail_upload($lang === "FR"
                ? "un fichier n'a pas été reçu correctement (code " . (int) $_FILES["hh_files"]["error"][$i] . ")."
                : "a file was not received correctly (code " . (int) $_FILES["hh_files"]["error"][$i] . ").", $lang, $dir);
        }
        $orig_name = basename($_FILES["hh_files"]["name"][$i]);
        $ext = strtolower(pathinfo($orig_name, PATHINFO_EXTENSION));
        if (!in_array($ext, $ALLOWED_EXT, true)) {
            fail_upload($lang === "FR"
                ? "format de fichier non autorisé : seuls les fichiers .txt et .zip sont acceptés."
                : "unsupported file type: only .txt and .zip files are accepted.", $lang, $dir);
        }
        $size = $_FILES["hh_files"]["size"][$i];
        $total_bytes += $size;
        if ($total_bytes > $MAX_TOTAL_BYTES) {
            fail_upload($lang === "FR"
                ? "la taille totale des fichiers dépasse la limite de 25 Mo."
                : "total file size exceeds the 25 MB limit.", $lang, $dir);
        }
        // Nom de fichier régénéré (jamais le nom fourni par l'utilisateur tel
        // quel dans le chemin final) -- évite tout risque de traversal ou de
        // collision, et évite d'exécuter quoi que ce soit d'inattendu.
        $safe_name = "hh_" . ($i + 1) . "_" . preg_replace('/[^a-zA-Z0-9_.-]/', '_', $orig_name);
        $dest = $dir . "/" . $safe_name;
        if (!move_uploaded_file($_FILES["hh_files"]["tmp_name"][$i], $dest)) {
            fail_upload($lang === "FR" ? "impossible d'enregistrer un fichier reçu." : "could not save an uploaded file.", $lang, $dir);
        }
        $saved_files[] = $safe_name;
    }
}

if (!$is_waitlist_only && empty($saved_files)) {
    fail_upload($lang === "FR"
        ? "aucun fichier de hand history valide n'a été reçu (.txt ou .zip uniquement)."
        : "no valid hand history file was received (.txt or .zip only).", $lang, $dir);
}

// ---------------------------------------------------------------------------
// 4. Sauvegarde de l'intake (JSON) -- lu ensuite par process_submission.py
// ---------------------------------------------------------------------------
$tools = $_POST["tools"] ?? [];
if (!is_array($tools)) {
    $tools = [];
}

$intake = [
    "token"          => $token,
    "submitted_at"   => date("c"),
    "language"       => $lang,
    "eligibility"    => $eligibility,
    "waitlist_only"  => $is_waitlist_only,
    "room"           => $room,
    "hero"           => $hero,
    "prenom"         => $prenom,
    "email"          => $email,
    "stakes"         => clean_line($_POST["stakes"] ?? ""),
    "experience"     => clean_line($_POST["experience"] ?? ""),
    "goal"           => clean_line($_POST["goal"] ?? ""),
    "study_time"     => clean_line($_POST["study_time"] ?? ""),
    "tools"          => array_map("clean_line", $tools),
    "study_format"   => clean_line($_POST["study_format"] ?? "Peu importe"),
    "study_trigger"  => clean_line($_POST["study_trigger"] ?? ""),
    "self_diagnosis" => trim((string) ($_POST["self_diagnosis"] ?? "")),
    "hh_files"       => $saved_files,
];

$intake_json = json_encode($intake, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE);
if ($intake_json === false || file_put_contents($dir . "/intake.json", $intake_json, LOCK_EX) === false) {
    fail_upload($lang === "FR" ? "impossible d'enregistrer les informations de la demande." : "could not save submission details.", $lang, $dir);
}

// ---------------------------------------------------------------------------
// 5. Notification e-mail à Olivier (best effort -- la soumission reste
//    enregistrée sur le disque même si l'envoi échoue, cf. note en haut)
// ---------------------------------------------------------------------------
$subject = $is_waitlist_only
    ? "[InMovement] Signal liste d'attente ($token)"
    : "[InMovement] Nouvelle demande de check-up ($token)";

$body_lines = [
    "Token : $token",
    "Dossier : private-uploads/$token/ (à récupérer par FTP/SFTP)",
    "Langue : $lang",
    "Éligibilité déclarée : $eligibility",
    "",
];
if (!$is_waitlist_only) {
    $body_lines = array_merge($body_lines, [
        "Salle : $room",
        "Hero (pseudo dans les mains) : $hero",
        "Prénom : $prenom",
        "Email : $email",
        "Stakes : " . ($intake["stakes"] ?: "-"),
        "Expérience : " . ($intake["experience"] ?: "-"),
        "Objectif : " . ($intake["goal"] ?: "-"),
        "Temps d'étude/semaine : " . ($intake["study_time"] ?: "-"),
        "Outils : " . (empty($tools) ? "-" : implode(", ", $intake["tools"])),
        "Format d'étude préféré : " . $intake["study_format"],
        "Déclencheur d'étude : " . ($intake["study_trigger"] ?: "-"),
        "Auto-diagnostic : " . ($intake["self_diagnosis"] ?: "-"),
        "Fichiers reçus : " . implode(", ", $saved_files) . " (" . round($total_bytes / 1024) . " Ko)",
        "",
        "Prochaine étape : python3 process_submission.py " . $token,
    ]);
} else {
    $body_lines[] = "Email : $email";
    $body_lines[] = "Auto-diagnostic / notes : " . (trim((string) ($_POST["self_diagnosis"] ?? "")) ?: "-");
    $body_lines[] = "";
    $body_lines[] = "Pas de fichiers -- probablement une liste d'attente, pas une vraie demande de check-up.";
}

$headers = "From: InMovement <$FROM_EMAIL>\r\nReply-To: $FROM_EMAIL\r\n";
@mail($NOTIFY_EMAIL, $subject, implode("\n", $body_lines), $headers);

// ---------------------------------------------------------------------------
// 6. Redirection vers la page de confirmation (honnête : pas de promesse de
//    traitement instantané -- cf. Playbook 2.16)
// ---------------------------------------------------------------------------
$thanks_path = $lang === "FR" ? "/fr/checkup-thanks.html" : "/checkup-thanks.html";
header("Location: " . $thanks_path);
exit;
