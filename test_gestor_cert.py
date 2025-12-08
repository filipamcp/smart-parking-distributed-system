from cryptography import x509
from cryptography.hazmat.primitives import serialization
import os
import sys
from datetime import datetime, timezone

print("A procurar certificado do Gestor...\n")

# --- LÓGICA DE PROCURA ROBUSTA DO CERTIFICADO ---
# Tentamos várias localizações possíveis para o ficheiro 'manager_cert.pem'.
possible_paths = [
    "manager_cert.pem",  # No diretório atual
    "certs/manager_cert.pem",  # Na subpasta 'certs/'
    "../manager_cert.pem",  # Um nível acima (se estiver numa subpasta)
    os.path.join(
        os.path.dirname(__file__), "manager_cert.pem"
    ),  # No diretório do script
]

CERT_PATH = None
for path in possible_paths:
    if os.path.exists(path):
        CERT_PATH = path
        print(f"Certificado encontrado: {os.path.abspath(path)}\n")
        break

# Se o certificado não for encontrado em nenhuma das localizações, terminamos.
if not CERT_PATH:
    print(" ERRO: Certificado 'manager_cert.pem' não encontrado!")
    print("\n Locais onde procurei:")
    for path in possible_paths:
        abs_path = os.path.abspath(path)
        exists = "✅" if os.path.exists(path) else "❌"
        print(f"   {exists} {abs_path}")

    print("\n SOLUÇÃO:")
    print("   1. Coloca 'manager_cert.pem' na raiz do projeto (Projeto-FSD/)")
    print("   2. OU na pasta 'certs/' (Projeto-FSD/certs/)")
    print(f"\n Pasta atual: {os.getcwd()}")
    sys.exit(1)

# --- CARREGAR E ANALISAR O CERTIFICADO ---
try:
    # 1. Ler o ficheiro PEM
    with open(CERT_PATH, "rb") as f:
        cert_pem = f.read()

    print(f" Ficheiro lido: {len(cert_pem)} bytes")

    # Mostrar apenas o início para verificar que é um PEM
    preview = cert_pem.decode("utf-8").split("\n")[:3]
    print(f"\n Início do certificado:")
    for line in preview:
        print(f"   {line}")
    print("   ...")

    # 2. Carregar o certificado X.509 para análise
    cert = x509.load_pem_x509_certificate(cert_pem)

    print("\n" + "=" * 60)
    print("CERTIFICADO DO GESTOR (CA) - VÁLIDO")
    print("=" * 60)

    # Impressão de informações essenciais (Subject e Issuer)
    print(f"\nSubject (Dono do certificado):")
    for attr in cert.subject:
        print(f"   • {attr.oid._name}: {attr.value}")

    print(f"\nIssuer (Quem emitiu o certificado):")
    for attr in cert.issuer:
        print(f"   • {attr.oid._name}: {attr.value}")

    # 3. Verificação do período de validade
    print("\nPeríodo de Validade:")
    # Normalizamos datas para UTC para garantir a comparação correta
    not_before = cert.not_valid_before.replace(tzinfo=timezone.utc)
    not_after = cert.not_valid_after.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)

    print(f"   • Válido DE:  {not_before}")
    print(f"   • Válido ATÉ: {not_after}")

    print()

    if not_before <= now <= not_after:
        print(" Certificado está dentro do período de validade!")
    else:
        print(" Certificado fora do período de validade!")

    # Outros dados importantes do certificado
    print(f"\n Número de Série:")
    print(f"   {cert.serial_number}")

    print(f"\n Algoritmo de Assinatura:")
    print(f"   {cert.signature_algorithm_oid._name}")

    # 4. Extrair e serializar a chave pública
    public_key = cert.public_key()
    public_key_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    print(f"\n Chave Pública do Gestor (RSA):")
    print("-" * 60)
    lines = public_key_pem.split("\n")
    print(lines[0])  # Imprime o BEGIN
    print(
        f"... ({len([l for l in lines if l and not l.startswith('-----')])} linhas de Base64) ..."
    )
    print(lines[-2] if lines[-1] == "" else lines[-1])  # Imprime o END
    print("-" * 60)

    print("\n" + "=" * 60)
    print(" CERTIFICADO CARREGADO COM SUCESSO!")
    print("=" * 60)

    # 5. Guardar a chave pública num ficheiro separado
    # Esta chave é essencial para verificar assinaturas do Gestor.
    output_dir = os.path.dirname(CERT_PATH) or "."
    output_path = os.path.join(output_dir, "manager_public_key.pem")

    print(f"\nA guardar chave pública extraída...")
    with open(output_path, "w") as f:
        f.write(public_key_pem)
    print(f"   Guardado em: {os.path.abspath(output_path)}")

    print("\nTESTE CONCLUÍDO COM SUCESSO!\n")

except FileNotFoundError as e:
    print(f" ERRO: {e}")
    print(f"\n Pasta atual: {os.getcwd()}")

except Exception as e:
    print(f" ERRO ao processar certificado: {e}")
    print("\n Stack trace completo:")
    import traceback

    traceback.print_exc()

    print("\n Possíveis causas:")
    print("   • Ficheiro corrompido")
    print("   • Formato inválido (não é PEM)")
    print("   • Certificado codificado incorretamente")
