"""
Script de test de connexion à la base de données
"""
from sqlalchemy import create_engine

def test_database_connection():
    # Configuration de la connexion (identique à celle de .env)
    DATABASE_URL = "mysql+mysqlconnector://network_user:Network%40123@localhost:3306/gestion-reseau"
    
    try:
        # Création du moteur de base de données
        engine = create_engine(DATABASE_URL)
        
        # Test de connexion
        with engine.connect() as connection:
            print("✅ Connexion réussie à la base de données 'gestion-reseau'")
            
            # Vérification des tables
            result = connection.execute("SHOW TABLES;")
            tables = [row[0] for row in result]
            print(f"\n📋 Tables disponibles :")
            for table in tables:
                print(f"   - {table}")
                
            # Vérification de l'utilisateur admin
            try:
                admin = connection.execute(
                    "SELECT username, email FROM users WHERE username = 'admin'"
                ).fetchone()
                
                if admin:
                    print(f"\n👤 Utilisateur admin trouvé : {admin[0]} ({admin[1]})")
                else:
                    print("\n⚠️  Avertissement : L'utilisateur admin n'a pas été trouvé")
                    
            except Exception as e:
                print(f"\n⚠️  Impossible de vérifier l'utilisateur admin : {str(e)}")
                
    except Exception as e:
        print(f"\n❌ Erreur de connexion : {str(e)}")
        print("\nVérifiez que :")
        print("1. Le serveur MySQL est en cours d'exécution")
        print("2. La base de données 'gestion-reseau' existe")
        print("3. L'utilisateur 'network_user' a les droits d'accès")
        print("4. Le mot de passe est correct")
        print("5. Le serveur MySQL écoute sur le port 3306")

if __name__ == "__main__":
    print("🔍 Test de connexion à la base de données...\n")
    test_database_connection()
