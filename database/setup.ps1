# Script de configuration initiale de la base de données
# Nécessite les droits d'administration pour exécuter les commandes MySQL

# Configuration
$mysqlPath = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
$rootPassword = Read-Host -Prompt "Entrez le mot de passe root de MySQL (laissez vide si aucun)"

# Vérifier si MySQL est accessible
if (-not (Test-Path $mysqlPath)) {
    Write-Error "MySQL n'est pas installé ou le chemin est incorrect. Veuillez installer MySQL 8.0+."
    exit 1
}

# Commande pour se connecter à MySQL
$mysqlCmd = "$mysqlPath -u root"
if ($rootPassword) {
    $mysqlCmd += " -p$rootPassword"
}

# Chemin du script SQL
$sqlScript = Join-Path $PSScriptRoot "setup.sql"

# Exécuter le script SQL
Write-Host "Exécution du script de configuration de la base de données..."
& $mysqlCmd -e "source $sqlScript"

# Vérifier si l'exécution a réussi
if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Configuration de la base de données terminée avec succès !" -ForegroundColor Green
    Write-Host "Base de données créée : network_manager"
    Write-Host "Utilisateur créé : network_user"
    Write-Host "Mot de passe : Network@123"
    Write-Host ""
    Write-Host "Vous pouvez maintenant démarrer l'application avec 'mvn spring-boot:run'"
} else {
    Write-Error "❌ Erreur lors de la configuration de la base de données."
}
