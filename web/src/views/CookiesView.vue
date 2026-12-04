<script setup lang="ts">
// Cookie policy (LGPD, ANPD cookie guide 2022). Every row was checked against the code on the
// date in COOKIES_UPDATED: admin session cookie (api/admin/deps.py), CSRF token kept in memory
// (admin/session.ts), localStorage keys (theme.ts, index.html, i18n.ts, placement/result.ts,
// admin/guard.ts), self-hosted fonts (main.ts) and the CSP in api/app.py (everything 'self').
// Only essential items exist, so there is no consent banner; if a non-essential cookie or script
// is ever added, it needs a banner with Accept, Reject and Settings first (docs/legal.md).
import LegalPage from '../components/LegalPage.vue'
import { COOKIES_UPDATED, OPERATOR } from '../legal'
import { useLocalePrefix } from '../programs'

const prefix = useLocalePrefix()

const sections = [
  { id: 'resumo', title: 'Resumo' },
  { id: 'o-que-e', title: 'O que são cookies e armazenamento local' },
  { id: 'site-publico', title: 'No site público' },
  { id: 'area-administrativa', title: 'Na área administrativa' },
  { id: 'terceiros', title: 'Terceiros' },
  { id: 'consentimento', title: 'Por que não há aviso de consentimento' },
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
      <li>O North usa <strong>só itens essenciais</strong>, sem os quais o site não funciona como você pediu.</li>
      <li>
        O site público não grava cookies. Guarda no seu navegador apenas o idioma, o tema e os resultados do
        teste de nivelamento, e nada disso é enviado para nós.
      </li>
      <li>
        Não usamos cookies nem scripts de medição de audiência, publicidade, redes sociais ou qualquer
        rastreamento. As fontes do site são servidas pelo próprio North, sem Google Fonts.
      </li>
    </ul>

    <h2 id="o-que-e">2. O que são cookies e armazenamento local</h2>
    <p>
      Cookie é um pequeno arquivo que um site grava no seu navegador e que volta ao servidor a cada pedido.
      O armazenamento local (localStorage) é parecido, mas fica só no navegador: o servidor não o recebe.
      Esta política trata dos dois, porque a lei olha para a finalidade, não para a tecnologia.
    </p>

    <h2 id="site-publico">3. No site público</h2>
    <p>Nenhum cookie. No armazenamento local do navegador:</p>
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
        </tbody>
      </table>
    </div>
    <p>
      Esses itens são criados só quando você escolhe um idioma, troca o tema ou termina o teste. Se o
      navegador bloquear o armazenamento, o site continua funcionando; ele apenas não lembra a escolha.
    </p>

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
      O site não carrega scripts, fontes, vídeos ou imagens de outros domínios: a política de segurança das
      páginas só permite conteúdo do próprio North. Os links para fontes oficiais abrem sites de terceiros,
      que têm as suas próprias políticas de cookies.
    </p>
    <p>
      A Cloudflare, Inc. fica entre o seu navegador e o servidor para proteger e entregar as páginas. Hoje
      ela não grava cookies no North. Se precisar verificar se um acesso vem de uma pessoa, por exemplo
      durante um ataque, pode gravar um cookie técnico de segurança (<code>__cf_bm</code> ou
      <code>cf_clearance</code>), que dura pouco tempo (em geral 30 minutos) e não serve para publicidade. Ela
      também pede ao navegador que avise sobre falhas de conexão (Network Error Logging), sem dados de
      navegação.
    </p>

    <h2 id="consentimento">6. Por que não há aviso de consentimento</h2>
    <p>
      Pela LGPD e pelo guia da ANPD, itens estritamente necessários para entregar o serviço que você pediu
      (manter a sessão, lembrar idioma e tema, guardar o resultado do teste que você fez) não dependem de
      consentimento, mas precisam ser informados, como fazemos aqui. Como o North não usa nada de medição,
      publicidade ou rastreamento, não há o que aceitar ou recusar, e por isso não mostramos banner.
    </p>
    <p>
      Se um dia passarmos a usar algum cookie ou script não essencial, ele só será ativado depois do seu
      aceite, por categoria, com as opções Aceitar, Recusar e Configurar igualmente fáceis, e esta página
      será atualizada antes.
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
    <p class="history">Histórico: 4 de dezembro de 2026, primeira versão.</p>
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
</style>
