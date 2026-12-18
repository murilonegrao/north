<script setup lang="ts">
// Privacy policy (LGPD). Every statement was checked against the code on the date in
// PRIVACY_UPDATED: browser storage (storage.ts, theme.ts, i18n.ts, placement/result.ts,
// admin/guard.ts), admin accounts and sessions (repository/models.py, auth/service.py),
// email (mail/, record 0007), institution contacts (record 0009) and correspondence (0002/R13).
// When the system changes (new data, new supplier, new integration), change this text with it.
import LegalPage from '../components/LegalPage.vue'
import { OPERATOR, PRIVACY_UPDATED } from '../legal'
import { useLocalePrefix } from '../programs'

const prefix = useLocalePrefix()

const sections = [
  { id: 'quem-somos', title: 'Quem somos' },
  { id: 'resumo', title: 'Resumo' },
  { id: 'visitantes', title: 'Quem visita o site' },
  { id: 'equipe', title: 'Equipe com acesso à área administrativa' },
  { id: 'instituicoes', title: 'Contatos de instituições de ensino' },
  { id: 'compartilhamento', title: 'Com quem compartilhamos' },
  { id: 'internacional', title: 'Transferência internacional' },
  { id: 'retencao', title: 'Por quanto tempo guardamos' },
  { id: 'seguranca', title: 'Segurança' },
  { id: 'direitos', title: 'Seus direitos' },
  { id: 'cookies', title: 'Cookies e armazenamento no navegador' },
  { id: 'mudancas', title: 'Mudanças nesta política' },
]
</script>

<template>
  <LegalPage title-key="legal.privacy.pageTitle" :updated="PRIVACY_UPDATED" :sections="sections">
    <p>
      Esta política explica como o North trata dados pessoais, conforme a Lei Geral de Proteção de Dados
      (Lei 13.709/2018, LGPD). Ela vale para o site público, para a área administrativa usada pela equipe e
      para os dados de contato de instituições de ensino que o North guarda.
    </p>

    <h2 id="quem-somos">1. Quem somos</h2>
    <p>
      O North reúne, a partir de fontes oficiais, informações sobre cursos de inglês e programas de mestrado
      no exterior para estudantes internacionais que levam a família. Cada valor exibido traz a fonte, a data
      e o status de verificação.
    </p>
    <ul>
      <li>Controlador: {{ OPERATOR.name }} ({{ OPERATOR.brand }}), CNPJ {{ OPERATOR.cnpj }}, {{ OPERATOR.city }}.</li>
      <li>Encarregado (DPO): canal <a :href="`mailto:${OPERATOR.contact}`">{{ OPERATOR.contact }}</a>.</li>
    </ul>

    <h2 id="resumo">2. Resumo</h2>
    <ul>
      <li>Para usar o site público você não cria conta e não informa nome, e-mail nem qualquer outro dado.</li>
      <li>
        Por padrão, o site público não usa cookies de medição nem publicidade; se a medição opcional do Google
        estiver habilitada na implantação, ela só usa cookies mediante o seu consentimento explícito por
        categoria (Google Consent Mode v2), sem envio de dados pessoais de identificação.
      </li>
      <li>
        O site público também usa o <strong>Pixel da Meta</strong> (Facebook e Instagram) para medir os nossos
        anúncios e mostrá-los de novo a quem visitou o site (remarketing), <strong>só se você aceitar</strong>
        a categoria Publicidade no aviso de preferências.
      </li>
      <li>
        O resultado do teste de nivelamento de inglês, o idioma e o tema escolhidos ficam só no seu navegador
        e não são enviados para nós.
      </li>
      <li>
        Não vendemos dados, não os usamos para publicidade sem o seu consentimento e não tomamos decisões
        automatizadas sobre você.
      </li>
    </ul>

    <h2 id="visitantes">3. Quem visita o site</h2>
    <h3>O que fica no seu navegador</h3>
    <p>
      O site grava no armazenamento local do seu navegador (localStorage), e só nele: o idioma escolhido, o
      tema claro ou escuro e o histórico dos seus resultados no teste de nivelamento de inglês (até 24
      resultados, com data, versão do teste e nível). Esses dados não saem do seu aparelho; você pode
      apagá-los a qualquer momento limpando os dados do site no navegador.
    </p>
    <h3>O que chega ao servidor</h3>
    <p>
      Para mostrar as páginas e buscar os programas e cursos, o seu navegador faz pedidos ao servidor. Como
      em qualquer site, cada pedido traz dados técnicos de conexão: endereço IP, data e hora, endereço
      pedido e identificação do navegador. Os filtros que você usa na busca vão no pedido, mas não são
      ligados a uma pessoa nem guardados em perfil.
    </p>
    <ul>
      <li>
        Finalidade: entregar o site, protegê-lo contra abuso e ataques e diagnosticar falhas. Base legal:
        legítimo interesse (art. 7º, IX) e cumprimento de obrigação legal de guarda de registros de acesso
        (art. 7º, II; art. 15 da Lei 12.965/2014, Marco Civil da Internet).
      </li>
    </ul>
    <p>
      <strong>Pixel da Meta, só com o seu aceite.</strong> Se você aceitar a categoria Publicidade, o seu
      navegador envia à Meta as páginas públicas que você visita no North, o clique em links de e-mail ou
      WhatsApp e dados técnicos (endereço IP, identificação do navegador e os cookies <code>_fbp</code> e
      <code>_fbc</code>). Não enviamos o texto da busca, o resultado do teste de nivelamento nem o seu nome ou
      e-mail, e o Pixel nunca funciona na área administrativa. Finalidade: medir anúncios e fazer remarketing.
      Base legal: consentimento (art. 7º, I). Para revogar, abra <strong>Preferências de cookies</strong> no
      rodapé e escolha <strong>Recusar tudo</strong>: o envio para na hora e esses cookies são apagados.
    </p>
    <h3 id="relatos">Relatos de erro e sugestões</h3>
    <p>
      Se você usar o formulário <strong>Reportar erro ou sugestão</strong>, recebemos por e-mail o que você
      escrever, o tipo (erro ou sugestão), o e-mail para resposta e o print, se você os informar, e também a
      página de onde veio, o idioma, a identificação do navegador e a versão do site; se você estiver na área
      administrativa, também o número e o nome da sua conta. Para limitar abusos, guardamos o endereço IP e a
      hora de cada envio por 30 dias. Finalidade: corrigir e melhorar o site e responder a você. Base legal:
      legítimo interesse (art. 7º, IX) e, para responder, o seu pedido (art. 7º, V). O print é apagado do
      sistema assim que o e-mail é enviado.
    </p>
    <p>
      O North não pede o seu perfil familiar, sua renda ou seus documentos. Os links para as fontes oficiais
      levam a sites de terceiros, que têm as suas próprias políticas.
    </p>

    <h2 id="equipe">4. Equipe com acesso à área administrativa</h2>
    <p>
      A área administrativa é usada só por quem cuida dos dados do North, com conta criada por um
      administrador. Para essas pessoas tratamos:
    </p>
    <ul>
      <li>
        Nome de usuário, papel (administrador, curador ou leitura), senha (guardada só em forma cifrada,
        nunca em texto) e segredo do segundo fator (TOTP): entrar e controlar o que cada conta pode fazer.
        Base legal: execução de contrato ou de procedimentos ligados a ele (art. 7º, V).
      </li>
      <li>
        E-mail, idioma e preferência de avisos: redefinir a senha, confirmar o e-mail e enviar avisos de
        segurança e de tarefas que falharam. Base legal: execução de contrato (art. 7º, V).
      </li>
      <li>
        Sessões (data, IP e identificação do navegador), tentativas de entrada (IP, usuário, data e
        resultado) e registro de auditoria (quem fez o quê, quando e de qual IP): segurança da conta,
        limite de tentativas e prestação de contas. Base legal: legítimo interesse (art. 7º, IX) e
        exercício regular de direitos (art. 7º, VI).
      </li>
    </ul>

    <h2 id="instituicoes">5. Contatos de instituições de ensino</h2>
    <p>
      Algumas listas oficiais publicadas por governos para que o público possa contatar as instituições
      (a lista ILEP e o registro TrustEd da Irlanda, o DAPIP e o diretório IPEDS do Departamento de Educação
      dos Estados Unidos) trazem o nome, o cargo, o e-mail ou o telefone de uma pessoa de contato da
      instituição.
    </p>
    <ul>
      <li>
        Finalidade: permitir que a equipe contate a instituição sobre os seus próprios cursos, para confirmar
        uma informação. É a mesma finalidade para a qual os dados foram publicados. Base legal: legítimo
        interesse (art. 7º, IX), com dados tornados públicos pelo poder público (art. 7º, §§ 3º e 4º).
      </li>
      <li>
        Esses contatos ficam numa tabela privada, nunca aparecem no site, na API pública, nos arquivos de dados
        abertos nem no código. Só a conta de administrador pode vê-los, e cada consulta fica registrada.
      </li>
      <li>Guardamos só a lista mais recente de cada fonte: a nova substitui a anterior.</li>
    </ul>
    <p>
      Quando uma secretaria internacional responde por escrito, a mensagem é guardada de forma privada como
      prova da informação. O site mostra só que houve "resposta escrita da secretaria internacional" e a
      data, e pode citar uma frase sobre o curso, sem nome nem e-mail de quem respondeu.
    </p>

    <h2 id="compartilhamento">6. Com quem compartilhamos</h2>
    <ul>
      <li>
        Cloudflare, Inc.: proteção e entrega das páginas. Recebe os dados técnicos de conexão de quem visita
        o site.
      </li>
      <li>
        Servidor da {{ OPERATOR.brand }}: roda o sistema e o banco de dados, com conexão cifrada entre eles.
      </li>
      <li>
        Hostinger (servidor de e-mail): envia os e-mails da área administrativa e os relatos de erro e
        sugestões. Recebe o destinatário, o assunto e o conteúdo de cada mensagem.
      </li>
      <li>
        Google LLC (opcional, apenas quando configurado pelo operador nas páginas públicas e conforme o seu
        consentimento no aviso de preferências): Google Tag Manager, Google Analytics 4 e Google Ads, para
        estatísticas agregadas de uso e medição de campanhas, sem envio de dados pessoais identificáveis.
      </li>
      <li>
        Meta Platforms, Inc. (só com o seu consentimento para Publicidade): recebe os dados do Pixel da Meta
        descritos na seção 3, para medição de anúncios e remarketing, e os trata conforme a sua própria
        política de privacidade.
      </li>
      <li>Autoridades, quando a lei ou uma ordem judicial obrigar.</li>
    </ul>
    <p>
      Os dados dos programas e cursos são públicos e abertos (licença CC BY 4.0), mas não contêm dados
      pessoais.
    </p>

    <h2 id="internacional">7. Transferência internacional</h2>
    <p>
      A Cloudflare tem rede global e pode tratar os dados técnicos de conexão fora do Brasil. Quando a
      medição opcional do Google estiver habilitada e autorizada por você, a Google LLC também pode tratar
      dados agregados de medição fora do Brasil. O mesmo vale para a Meta Platforms, Inc., se você autorizar a
      Publicidade. Essas transferências se apoiam nas garantias contratuais dos
      fornecedores, conforme o art. 33 da LGPD.
    </p>

    <h2 id="retencao">8. Por quanto tempo guardamos</h2>
    <ul>
      <li>No seu navegador: até você apagar. Do teste de nivelamento ficam só os 24 resultados mais recentes.</li>
      <li>
        Registros técnicos de conexão: pelo tempo necessário para a segurança do site e o exigido pelo Marco
        Civil da Internet.
      </li>
      <li>
        Equipe: os dados da conta ficam enquanto ela existir. Tentativas de entrada e sessões encerradas são
        apagadas após 30 dias; links de redefinição e confirmação, 7 dias após vencerem; cópias dos e-mails
        enviados, após 90 dias (o conteúdo de e-mails com link de acesso é apagado logo após o envio).
      </li>
      <li>
        Relatos de erro e sugestões: o e-mail recebido fica na caixa da equipe pelo tempo necessário para
        tratar o relato; a cópia no sistema, por 90 dias; o IP e a hora do envio, por 30 dias.
      </li>
      <li>
        Registro de auditoria: não é alterado nem apagado, porque serve de prova de quem fez o quê.
      </li>
      <li>Contatos de instituições: até a próxima versão da lista oficial de onde vieram.</li>
    </ul>

    <h2 id="seguranca">9. Segurança</h2>
    <p>
      Conexão sempre criptografada (HTTPS), senhas cifradas, segundo fator obrigatório na área
      administrativa, sessões que expiram (após 2 horas sem uso e no máximo em 12 horas), limite de
      tentativas de entrada, registro de auditoria que não pode ser alterado e acesso aos dados privados
      restrito por papel. Em caso de incidente de segurança que possa causar risco ou dano relevante,
      avisamos as pessoas afetadas e a Autoridade Nacional de Proteção de Dados (ANPD).
    </p>

    <h2 id="direitos">10. Seus direitos</h2>
    <p>
      Você pode, a qualquer momento (art. 18 da LGPD): confirmar se tratamos seus dados, acessá-los,
      corrigi-los, pedir a anonimização, o bloqueio ou a exclusão do que for desnecessário, pedir a
      portabilidade, saber com quem compartilhamos e se opor a um tratamento feito com base no legítimo
      interesse.
    </p>
    <ul>
      <li>
        Escreva para <a :href="`mailto:${OPERATOR.contact}`">{{ OPERATOR.contact }}</a>. Respondemos em até
        15 dias.
      </li>
      <li>
        Os dados guardados no seu navegador estão sob o seu controle: o teste de nivelamento permite exportar
        os resultados, e limpar os dados do site apaga tudo.
      </li>
      <li>Você também pode reclamar à ANPD.</li>
    </ul>

    <h2 id="cookies">11. Cookies e armazenamento no navegador</h2>
    <p>
      Por padrão, o site público não grava cookies. A área administrativa usa um único cookie essencial, de
      sessão (<code>__Host-north_admin</code>), criado só quando alguém da equipe entra; ele não serve para
      rastrear e some ao sair ou quando a sessão expira. Quando as ferramentas opcionais do Google estiverem
      habilitadas, cookies de análise ou publicidade só são ativados após o seu aceite no aviso de
      preferências (e a escolha fica em <code>north.consent</code>). O mesmo vale para os cookies do Pixel da
      Meta (<code>_fbp</code> e <code>_fbc</code>). A lista completa, com nome, finalidade e
      duração de cada item, está na
      <RouterLink :to="`/${prefix}/cookies`">Política de cookies</RouterLink>.
    </p>

    <h2 id="mudancas">12. Mudanças nesta política</h2>
    <p>
      Quando esta política mudar, publicamos a nova versão nesta página com a data de atualização. Veja
      também os <RouterLink :to="`/${prefix}/terms`">Termos de uso</RouterLink>.
    </p>
    <p class="history">
      Histórico: 4 de dezembro de 2026, primeira versão e link para a Política de cookies; 6 de dezembro de
      2026, inclusão das regras de medição opcional do Google com Consent Mode v2; 9 de dezembro de 2026,
      inclusão do Pixel da Meta, mediante consentimento, e uso para publicidade só com consentimento; 18 de
      dezembro de 2026, inclusão do formulário de relatos de erro e sugestões.
    </p>
  </LegalPage>
</template>
