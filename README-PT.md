# Newteen Cloud — build automático a partir do GitHub

Este repositório acompanha o cliente oficial `nextcloud/android`. Todos os dias o GitHub Actions
verifica se saiu uma versão estável nova; se sim, clona-a, aplica o branding Newteen e o servidor
`https://cloud.newteen.pt`, compila, **assina com a tua chave** e publica o APK nas *Releases* deste repositório.
Os telemóveis recebem a atualização pelo **Obtainium**, que vigia essas Releases.

> Não é possível receber atualizações da app oficial: o Android só atualiza apps com o mesmo
> ID e a mesma assinatura. Esta app (`pt.newteen.cloud`) é independente e pode coexistir com a oficial.

## Configuração (uma só vez)

1. Cria um repositório **público** no GitHub (a licença GPL do Nextcloud obriga a disponibilizar o código
   fonte; é também o que permite ao Obtainium ler as Releases sem token) e carrega o conteúdo desta pasta.
2. Cria a chave de assinatura (guarda o ficheiro e as passwords num local seguro: **sem esta chave nunca
   mais consegues publicar atualizações compatíveis**):
   ```
   keytool -genkeypair -v -keystore newteen-release.jks -alias newteen -keyalg RSA -keysize 4096 -validity 10000
   base64 -w0 newteen-release.jks > keystore.b64      # macOS: base64 -i newteen-release.jks -o keystore.b64
   ```
3. No GitHub: **Settings → Secrets and variables → Actions → New repository secret**:
   | Nome | Valor |
   |---|---|
   | `KEYSTORE_B64` | conteúdo de `keystore.b64` |
   | `KEYSTORE_PASSWORD` | password do keystore |
   | `KEY_ALIAS` | `newteen` (ou o alias escolhido) |
   | `KEY_PASSWORD` | password da chave (opcional; se vazio usa a do keystore) |
4. Separador **Actions** → *Newteen Cloud - compilar...* → **Run workflow**. A primeira compilação demora 20-40 min.
5. No fim, o APK aparece em **Releases**.

## Instalar e atualizar nos telemóveis
1. Instala o [Obtainium](https://obtainium.imranr.dev/).
2. Adiciona a app com o URL do teu repositório GitHub.
3. O Obtainium verifica as Releases e atualiza por cima, mantendo os dados, porque a assinatura é sempre a mesma.

## O que é personalizado
- Nome **Newteen Cloud**, ícones e cores.
- Servidor `https://cloud.newteen.pt` pré-definido e campo de servidor escondido (`server_url` / `show_server_url_input`).
- `applicationId` = `pt.newteen.cloud`, com contas e authorities próprios.

## Se uma compilação falhar
- **"`server_url` não existe"**: o upstream mudou a forma de configurar o branding. O build pára de propósito,
  para nunca publicares um APK sem o servidor fixo. Ajusta `scripts/patch_project.py`.
- **Erro de Java/Gradle**: o workflow usa JDK 17 (`java-version` em `.github/workflows/build.yml`); se o upstream exigir outro, altera aí.
- **Forçar nova versão com o mesmo código upstream**: Run workflow → `force`. Atenção: o Android só aceita atualizações com
  `versionCode` superior, por isso para a mesma versão upstream isto serve só para reinstalação manual.

## Limitações
- Variante `generic`: sem push via Google (FCM). Para notificações push seria preciso a variante `gplay` e um projeto Firebase próprio.
- Mantém os avisos de copyright e licença do Nextcloud e não apresentes a app como oficial da Nextcloud.
- Esta configuração não foi testada contra o código atual do Nextcloud (o ambiente onde foi preparada não tem internet):
  o primeiro *run* no GitHub é o teste real.
