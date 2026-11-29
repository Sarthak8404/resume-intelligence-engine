from app.services.auth import hash_password, verify_password

password = "testpassword123"

hashed = hash_password(password)

print("Hashed:", hashed)
print("Correct password:", verify_password(password, hashed))
print("Wrong password:", verify_password("wrongpassword", hashed))