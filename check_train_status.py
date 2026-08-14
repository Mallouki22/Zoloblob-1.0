"""Check training status"""
import os, time

print("=== Modele ===")
if os.path.exists("models/xgboost_gold.pkl"):
    mtime = os.path.getmtime("models/xgboost_gold.pkl")
    print(f"Existe, modifie: {time.ctime(mtime)}")
    size = os.path.getsize("models/xgboost_gold.pkl")
    print(f"Taille: {size/1024/1024:.2f} MB")
else:
    print("Pas encore genere")

print()
print("=== train_output.log ===")
try:
    with open("logs/train_output.log", "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    print(f"Lignes: {len(lines)}")
    for line in lines[-30:]:
        print(line.rstrip())
except FileNotFoundError:
    print("Fichier inexistant")
except Exception as e:
    print(f"Erreur: {e}")

print()
print("=== train_error.log (tail 30) ===")
try:
    with open("logs/train_error.log", "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    print(f"Lignes: {len(lines)}")
    for line in lines[-30:]:
        print(line.rstrip())
except FileNotFoundError:
    print("Fichier inexistant")
except Exception as e:
    print(f"Erreur: {e}")

