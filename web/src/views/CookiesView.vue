<script setup lang="ts">
// Cookie policy (LGPD, ANPD cookie guide 2022). Every row was checked against the code on the
// date in COOKIES_UPDATED: admin session cookie (api/admin/deps.py), CSRF token kept in memory
// (admin/session.ts), localStorage keys (theme.ts, index.html, i18n.ts, placement/result.ts,
// analytics.ts, admin/guard.ts), self-hosted fonts (main.ts), optional Google tags with Consent
// Mode v2 (api/seo.py, analytics.ts, ConsentBanner.vue), the Meta Pixel (metaPixel.ts), and the
// CSP in api/app.py.
import { computed } from 'vue'
import { isTrackingEnabled, openConsentPreferences } from '../analytics'
import LegalPage from '../components/LegalPage.vue'
import { COOKIES_UPDATED, OPERATOR } from '../legal'
import { useLocalePrefix } from '../programs'

const prefix = useLocalePrefix()
const trackingEnabled = computed(() => isTrackingEnabled())

const sections = [
  { id: 'resumo', title: 'Resumo' },
  { id: 'o-que-e', title: 'O que são cookies e armazenamento local' },
  { id: 'site-publico', title: 'No site público' },
  { id: 'area-administrativa', title: 'Na área administrativa' },
  { id: 'terceiros', title: 'Terceiros' },
  { id: 'consentimento', title: 'Consentimento e preferências' },
  { id: 'controle', title: 'Como apagar ou bloquear' },
  { id: 'contato', title: 'Contato e mudanças' },
]
</script>

<template>
  <LegalPage title-key="legal.cookies.pageTitle" :updated="COOKIES_UPDATED" :sections="sections">
    <p>
      Esta política explica o que o North guarda no seu navegador e por quê, conforme a Lei Geral de
      Proteção de Dados (Lei 13.709/2018, LGPD) e o Guia orientativo sobre cookies da ANPD. Controlador:
      {{ OPERATOR.name }} ({{ OPERATOR.brand }}), CNPJ {{ OPERATOR.cnpj }}, contato
      <a :href="`mailto:${OPERATOR.contact}`">{{ OPERATOR.contact }}</a>.
    </p>

    <h2 id="resumo">1. Resumo</h2>
    <ul>
      <li>
        Por padrão, o North usa <strong>só itens essenciais</strong> (idioma, tema e resultados do teste de
        nivelamento no seu navegador). As fontes do site são servidas pelo próprio North, sem Google Fonts.
      </li>
      <li>
        Quando a medição opcional (Google Tag Manager, Google Analytics 4 ou Google Ads) estiver habilitada na
        implantação, os cookies de análise e publicidade começam <strong>negados por padrão</strong> (Google
        Consent Mode v2) e só são ativados com a sua escolha explícita no aviso de preferências.
      </li>
      <li>
        O <strong>Pixel da Meta</strong> só é carregado depois que você aceita a categoria Publicidade. Sem o
        aceite, nada é enviado à Meta e nenhum cookie dela é gravado.
      </li>
      <li>
        Quando nenhuma ferramenta de medição estiver configurada no servidor, nenhum script externo do Google
        ou da Meta é carregado e nenhum aviso de consentimento é exibido.
      </li>
    </ul>

    <h2 id="o-que-e">2. O que são cookies e armazenamento local</h2>
    <p>
      Cookie é um pequeno arquivo que um site grava no seu navegador e que volta ao servidor a cada pedido.
      O armazenamento local (localStorage) é parecido, mas fica só no navegador: o servidor não o recebe.
      Esta política trata dos dois, porque a lei olha para a finalidade, não para a tecnologia.
    </p>

    <h2 id="site-publico">3. No site público</h2>
    <p>Nenhum cookie sem o seu aceite. No armazenamento local do navegador:</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr><th scope="col">Nome</th><th scope="col">Para quê</th><th scope="col">Duração</th></tr>
        </thead>
        <tbody>
          <tr>
            <td><code>north.locale</code></td>
            <td>Lembrar o idioma que você escolheu.</td>
            <td>Até você apagar</td>
          </tr>
          <tr>
            <td><code>north.theme</code></td>
            <td>Lembrar o tema claro ou escuro, para a página não piscar ao abrir.</td>
            <td>Até você apagar</td>
          </tr>
          <tr>
            <td><code>north.placement.results</code></td>
            <td>
              Guardar os seus resultados no teste de nivelamento de inglês (data, versão do teste e nível),
              para você comparar quando refizer. Ficam só os 24 mais recentes.
            </td>
            <td>Até você apagar</td>
          </tr>
          <tr>
            <td><code>north.consent</code></td>
            <td>
              Guardar a sua escolha de consentimento (medição de audiência e publicidade) quando as
              ferramentas opcionais do Google ou da Meta estiverem habilitadas.
            </td>
            <td>Até você alterar ou apagar</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p>
      Esses itens essenciais são criados só quando você escolhe um idioma, troca o tema, termina o teste ou
      salva suas preferências de consentimento. Se o navegador bloquear o armazenamento, o site continua
      funcionando; ele apenas não lembra a escolha.
    </p>
    <p>Só se você aceitar a categoria <strong>Publicidade</strong>, o Pixel da Meta grava estes cookies:</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr><th scope="col">Nome</th><th scope="col">Para quê</th><th scope="col">Duração</th></tr>
        </thead>
        <tbody>
          <tr>
            <td><code>_fbp</code></td>
            <td>Identificar o navegador para medir anúncios e fazer remarketing na Meta.</td>
            <td>90 dias, ou até você recusar</td>
          </tr>
          <tr>
            <td><code>_fbc</code></td>
            <td>Guardar o identificador do clique quando você chega por um anúncio da Meta.</td>
            <td>90 dias, ou até você recusar</td>
          </tr>
        </tbody>
      </table>
    </div>

    <h2 id="area-administrativa">4. Na área administrativa</h2>
    <p>Usada só pela equipe que cuida dos dados, com conta criada por um administrador.</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr><th scope="col">Nome</th><th scope="col">Tipo</th><th scope="col">Para quê</th><th scope="col">Duração</th></tr>
        </thead>
        <tbody>
          <tr>
            <td><code>__Host-north_admin</code></td>
            <td>Cookie</td>
            <td>
              Manter a pessoa conectada depois de entrar. Só é criado no login, não pode ser lido por scripts
              (HttpOnly), só trafega por conexão segura e não é enviado a partir de outros sites.
            </td>
            <td>Até sair, 2 horas sem uso ou no máximo 12 horas</td>
          </tr>
          <tr>
            <td><code>north.admin.locale</code></td>
            <td>Armazenamento local</td>
            <td>Lembrar o idioma da área administrativa.</td>
            <td>Até apagar</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p>
      A proteção contra envio falsificado de formulários (CSRF) usa um código que fica só na memória da
      página aberta, não em cookie, e some quando a aba é fechada.
    </p>

    <h2 id="terceiros">5. Terceiros</h2>
    <p>
      As fontes do site são servidas pelo próprio North (sem Google Fonts). Quando nenhuma tag do Google nem o
      Pixel da Meta estiver configurado no servidor, a política de segurança (CSP) só permite scripts e conteúdo do próprio
      North. Os links para fontes oficiais abrem sites de terceiros, que têm as suas próprias políticas de
      cookies.
    </p>
    <p>
      Quando o operador configurar identificadores do Google (Google Tag Manager, Google Analytics 4 ou Google
      Ads) nas páginas públicas, os domínios oficiais do Google são liberados na CSP apenas nessas páginas
      (nunca na área administrativa), com Google Consent Mode v2 configurado como negado por padrão
      (<code>analytics_storage</code>, <code>ad_storage</code>, <code>ad_user_data</code> e
      <code>ad_personalization</code> em <code>denied</code>) até que você aceite por categoria. Nenhum dado
      pessoal de identificação (nome, e-mail, texto digitado na busca ou resultado do teste de nivelamento) é
      enviado ao Google.
    </p>
    <p>
      O Pixel da Meta (Meta Platforms, Inc., dona do Facebook e do Instagram) serve para medir os nossos
      anúncios e mostrá-los de novo a quem visitou o site (remarketing). Com o seu aceite em Publicidade, ele
      recebe as páginas públicas visitadas, o clique em links de e-mail ou WhatsApp e dados técnicos do
      navegador. Nunca funciona na área administrativa e não recebe o texto da busca, o resultado do teste de
      nivelamento, o seu nome nem o seu e-mail.
    </p>
    <p>
      A Cloudflare, Inc. fica entre o seu navegador e o servidor para proteger e entregar as páginas. Hoje
      ela não grava cookies no North. Se precisar verificar se um acesso vem de uma pessoa, por exemplo
      durante um ataque, pode gravar um cookie técnico de segurança (<code>__cf_bm</code> ou
      <code>cf_clearance</code>), que dura pouco tempo (em geral 30 minutos) e não serve para publicidade. Ela
      também pede ao navegador que avise sobre falhas de conexão (Network Error Logging), sem dados de
      navegação.
    </p>

    <h2 id="consentimento">6. Consentimento e preferências</h2>
    <p>
      Pela LGPD, pelo GDPR e pelo guia da ANPD, itens estritamente necessários para entregar o serviço que
      você pediu (manter a sessão administrativa, lembrar idioma e tema, guardar o resultado do teste no seu
      navegador e registrar a sua escolha de consentimento) não dependem de consentimento, mas são informados
      aqui.
    </p>
    <p>
      Quando a medição opcional do Google e o Pixel da Meta estiverem desativados no servidor, nenhum cookie de análise ou
      publicidade existe e nenhum banner é exibido. Quando algum estiver ativado, mostramos um aviso discreto com
      as opções <strong>Aceitar tudo</strong>, <strong>Recusar tudo</strong> e <strong>Preferências</strong>
      igualmente acessíveis; você pode mudar ou revogar a sua escolha a qualquer momento pelo link
      <strong>Preferências de cookies</strong> no rodapé. Ao recusar a Publicidade, o Pixel da Meta para de
      enviar dados e os cookies <code>_fbp</code> e <code>_fbc</code> são apagados.
    </p>
    <p v-if="trackingEnabled">
      <button type="button" class="prefs-button" data-test="cookies-open-prefs" @click="openConsentPreferences">
        Gerenciar preferências de cookies agora
      </button>
    </p>

    <h2 id="controle">7. Como apagar ou bloquear</h2>
    <ul>
      <li>
        Nas configurações do navegador, limpe os dados do site (cookies e dados de sites) para apagar tudo o
        que está nas tabelas acima. Uma janela anônima apaga tudo ao ser fechada.
      </li>
      <li>O teste de nivelamento permite exportar os seus resultados antes de apagar.</li>
      <li>
        Você pode bloquear cookies e armazenamento local no navegador. O site público continua funcionando;
        a área administrativa precisa do cookie de sessão para o login.
      </li>
    </ul>

    <h2 id="contato">8. Contato e mudanças</h2>
    <p>
      Dúvidas ou pedidos: <a :href="`mailto:${OPERATOR.contact}`">{{ OPERATOR.contact }}</a>. Quando esta
      política mudar, publicamos a nova versão nesta página com a data de atualização. Veja também a
      <RouterLink :to="`/${prefix}/privacy`">Política de privacidade</RouterLink> e os
      <RouterLink :to="`/${prefix}/terms`">Termos de uso</RouterLink>.
    </p>
    <p class="history">
      Histórico: 4 de dezembro de 2026, primeira versão; 6 de dezembro de 2026, inclusão de
      <code>north.consent</code> e das regras de consentimento (Google Consent Mode v2) para medição opcional;
      9 de dezembro de 2026, inclusão do Pixel da Meta.
    </p>
  </LegalPage>
</template>

<style scoped>
.table-wrap {
  overflow-x: auto;
  margin-block: 0.75rem;
}
table {
  inline-size: 100%;
  border-collapse: collapse;
  font-size: 0.875rem;
}
th,
td {
  padding-block: 0.5rem;
  padding-inline: 0.625rem;
  border-block-end: 1px solid var(--border);
  text-align: start;
  vertical-align: top;
}
th {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  font-weight: 500;
  color: var(--text-muted);
}
td code {
  overflow-wrap: anywhere;
}
.prefs-button {
  font-family: var(--font-mono);
  font-size: 0.8125rem;
  color: var(--text);
  background: var(--surface);
  border: 1px solid var(--field-border);
  border-radius: var(--radius);
  padding-block: 0.4375rem;
  padding-inline: 0.875rem;
  cursor: pointer;
}
.prefs-button:hover {
  border-color: var(--accent);
}
</style>
