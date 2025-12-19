from cryptography import x509
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.exceptions import InvalidSignature
import os
import sys
from datetime import datetime, timezone

print("A procurar certificado do Gestor...\n")

# --- LÓGICA DE PROCURA ROBUSTA DO CERTIFICADO ---
possible_paths = [
    "manager_cert.pem",
    "certs/manager_cert.pem",
    "../manager_cert.pem",
    os.path.join(os.path.dirname(__file__), "manager_cert.pem"),
]

CERT_PATH = None
for path in possible_paths:
    if os.path.exists(path):
        CERT_PATH = path
        print(f"Certificado encontrado: {os.path.abspath(path)}\n")
        break

if not CERT_PATH:
    print(" ERRO: Certificado 'manager_cert.pem' não encontrado!")
    sys.exit(1)

try:

    # CERTIFICADO DO GESTOR (CA)

    with open(CERT_PATH, "rb") as f:
        cert_pem = f.read()

    cert = x509.load_pem_x509_certificate(cert_pem)

    # Verificação temporal do Gestor
    now = datetime.now(timezone.utc)
    if not (
        cert.not_valid_before.replace(tzinfo=timezone.utc)
        <= now
        <= cert.not_valid_after.replace(tzinfo=timezone.utc)
    ):
        print(" ERRO: Certificado do Gestor fora do período de validade.")
        sys.exit(1)

    public_key_gestor = cert.public_key()

    # PARTE 1 — VERIFICAÇÃO DO CERTIFICADO DO PARQUE
    # (RSA + PKCS1v15 + SHA256)

    PARK_CERT_PATH = "certs/park_cert.pem"

    if not os.path.exists(PARK_CERT_PATH):
        print(" ERRO: Certificado do Parque não encontrado.")
        sys.exit(1)

    with open(PARK_CERT_PATH, "rb") as f:
        park_cert_pem = f.read()

    park_cert = x509.load_pem_x509_certificate(park_cert_pem)

    # Verificação temporal do Parque
    if not (
        park_cert.not_valid_before.replace(tzinfo=timezone.utc)
        <= now
        <= park_cert.not_valid_after.replace(tzinfo=timezone.utc)
    ):
        print(" ERRO: Certificado do Parque fora do período de validade.")
        sys.exit(1)

    # Verificação criptográfica da assinatura do certificado
    public_key_gestor.verify(
        signature=park_cert.signature,
        data=park_cert.tbs_certificate_bytes,
        padding=padding.PKCS1v15(),
        algorithm=hashes.SHA256(),
    )

    print("\n CERTIFICADO DO PARQUE VALIDADO COM SUCESSO")

    # PARTE 2 — VERIFICAÇÃO DA ASSINATURA DA MENSAGEM
    # (RSA + PSS + SHA256)

    print("\nA verificar assinatura da mensagem...")

    # --- EXEMPLO DE DADOS RECEBIDOS ---
    # (normalmente viriam de uma resposta HTTP / payload JSON)
    mensagem = "Mensagem recebida do Parque"
    assinatura_recebida = "ASSINATURA_DO_PARQUE"

    # 1. Codificar assinatura em cp437 → bytes
    assinatura_bytes = assinatura_recebida.encode("cp437")

    # 2. Obter chave pública do Parque a partir do certificado validado
    public_key_parque = park_cert.public_key()

    # 3. Verificar assinatura (PSS + SHA256)
    try:
        public_key_parque.verify(
            signature=assinatura_bytes,
            data=mensagem.encode("utf-8"),
            padding=padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH,
            ),
            algorithm=hashes.SHA256(),
        )

        print("\n" + "=" * 60)
        print(" ASSINATURA DA MENSAGEM VÁLIDA")
        print(" Verificada com RSA-PSS + SHA256")
        print("=" * 60)

    except InvalidSignature:
        print("\n" + "=" * 60)
        print(" ERRO: Assinatura da mensagem é INVÁLIDA")
        print("=" * 60)
        sys.exit(1)

    print("\nPROCESSO CONCLUÍDO COM SUCESSO\n")

except Exception as e:
    print(f" ERRO: {e}")
    import traceback
    traceback.print_exc()