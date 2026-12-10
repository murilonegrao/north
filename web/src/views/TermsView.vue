<script setup lang="ts">
// Terms of use. Checked against what the app does on the date in TERMS_UPDATED: public site with
// no account (programs, English courses, placement test), admin area for the team only, code under
// AGPL-3.0 and data under CC BY 4.0 (LICENSE, DATA_LICENSE.md), notice NFR-11 (not immigration advice).
import LegalPage from '../components/LegalPage.vue'
import { OPERATOR, TERMS_UPDATED } from '../legal'
import { useLocalePrefix } from '../programs'

const prefix = useLocalePrefix()

const sections = [
  { id: 'quem-presta', title: 'Quem presta o serviço' },
  { id: 'o-que-e', title: 'O que o North é e o que não é' },
  { id: 'dados', title: 'Sobre os dados exibidos' },
  { id: 'nivelamento', title: 'Teste de nivelamento de inglês' },
  { id: 'uso', title: 'Uso permitido' },
  { id: 'area-administrativa', title: 'Área administrativa' },
  { id: 'licencas', title: 'Código, dados e marca' },
  { id: 'preco', title: 'Preço' },
  { id: 'responsabilidade', title: 'Disponibilidade e responsabilidade' },
  { id: 'privacidade', title: 'Privacidade' },
  { id: 'mudancas', title: 'Mudanças nestes termos' },
  { id: 'foro', title: 'Lei e foro' },
]
</script>

<template>
  <LegalPage title-key="legal.terms.pageTitle" :updated="TERMS_UPDATED" :sections="sections">
    <p>
      Estes termos regem o uso do North. Ao usar o site, você declara que leu e aceita estes termos e a
      <RouterLink :to="`/${prefix}/privacy`">Política de privacidade</RouterLink>.
    </p>

    <h2 id="quem-presta">1. Quem presta o serviço</h2>
    <p>
      {{ OPERATOR.name }} ({{ OPERATOR.brand }}), CNPJ {{ OPERATOR.cnpj }}, {{ OPERATOR.city }}, contato
      <a :href="`mailto:${OPERATOR.contact}`">{{ OPERATOR.contact }}</a>.
    </p>

    <h2 id="o-que-e">2. O que o North é e o que não é</h2>
    <p>
      O North é um site que organiza informações de fontes oficiais (dados de governos e as páginas dos
      próprios programas) para quem quer estudar no exterior levando a família: nível de inglês, cursos de
      inglês, programas de mestrado e, em seguida, custo e regras para a família.
    </p>
    <p>
      O North não é assessoria imigratória, jurídica, educacional nem financeira. Não é agência de
      intercâmbio, não representa nenhuma instituição de ensino ou governo, não faz inscrição, não emite
      documento e não garante admissão nem visto. As decisões são suas: confira sempre a fonte oficial
      antes de decidir.
    </p>

    <h2 id="dados">3. Sobre os dados exibidos</h2>
    <ul>
      <li>
        Cada valor traz a fonte, a data em que foi colhido e o status de verificação. Valor sem confirmação
        aparece como desconhecido, não como negativo.
      </li>
      <li>
        Regras de imigração, preços, prazos e requisitos mudam, e as fontes podem ter erros ou atrasos.
        Trabalhamos para manter os dados corretos e atualizados, mas não garantimos que estejam completos ou
        em dia no momento em que você os consulta.
      </li>
      <li>
        Encontrou um erro? Escreva para <a :href="`mailto:${OPERATOR.contact}`">{{ OPERATOR.contact }}</a>,
        de preferência com o link da fonte oficial.
      </li>
    </ul>

    <h2 id="nivelamento">4. Teste de nivelamento de inglês</h2>
    <p>
      O teste de nivelamento dá uma estimativa do seu nível para orientar o próximo passo. Não é um exame
      oficial, não substitui IELTS, TOEFL ou outros testes aceitos pelas instituições e não gera certificado.
      As equivalências com esses testes são aproximadas. Os resultados ficam só no seu navegador.
    </p>

    <h2 id="uso">5. Uso permitido</h2>
    <p>O site é público e não exige cadastro. É proibido:</p>
    <ul>
      <li>usar o North para fim ilegal ou para enganar outras pessoas sobre a origem dos dados;</li>
      <li>tentar entrar na área administrativa sem autorização ou acessar dados que não são públicos;</li>
      <li>atacar, sobrecarregar ou interferir no funcionamento do site.</li>
    </ul>
    <p>
      Para reutilizar os dados em volume, use a API pública com moderação, sem sobrecarregar o site.
    </p>

    <h2 id="area-administrativa">6. Área administrativa</h2>
    <p>
      A área administrativa é restrita à equipe que cuida dos dados, com conta criada por um administrador.
      Quem tem conta guarda a própria senha e o segundo fator, responde pelo que fizer com eles e usa os
      dados privados (como os contatos de instituições) só para a finalidade descrita na Política de
      privacidade. O acesso pode ser suspenso a qualquer momento em caso de mau uso.
    </p>

    <h2 id="licencas">7. Código, dados e marca</h2>
    <ul>
      <li>O código do North é aberto, sob a licença AGPL-3.0.</li>
      <li>
        Os dados publicados pelo North estão sob a licença CC BY 4.0: você pode reutilizá-los citando o North
        como fonte. Os dados de origem continuam sujeitos às condições das fontes oficiais.
      </li>
      <li>O nome North, o símbolo e a identidade visual pertencem à {{ OPERATOR.brand }}.</li>
    </ul>

    <h2 id="preco">8. Preço</h2>
    <p>
      O uso do North é gratuito. Se algum recurso passar a ser cobrado, o preço e as condições serão
      informados antes e só valerão com o seu aceite.
    </p>

    <h2 id="responsabilidade">9. Disponibilidade e responsabilidade</h2>
    <p>
      Trabalhamos para manter o site no ar, mas não garantimos funcionamento sem interrupção. Não
      respondemos por decisões tomadas com base nas informações do site, por mudanças feitas pelas fontes
      oficiais ou pelas instituições, pelo conteúdo de sites de terceiros para os quais o North aponta, nem
      por falhas causadas pela sua conexão ou por terceiros, salvo o que a lei não permite limitar.
    </p>

    <h2 id="privacidade">10. Privacidade</h2>
    <p>
      O tratamento de dados pessoais está descrito na
      <RouterLink :to="`/${prefix}/privacy`">Política de privacidade</RouterLink>. Em resumo: o site público
      não pede cadastro, só usa cookies de medição e publicidade se você aceitar e guarda o resultado do
      teste de nivelamento só no seu navegador.
    </p>

    <h2 id="mudancas">11. Mudanças nestes termos</h2>
    <p>
      Quando estes termos mudarem, publicamos a nova versão nesta página com a data de atualização. O uso
      do site depois da mudança vale como aceite da nova versão.
    </p>

    <h2 id="foro">12. Lei e foro</h2>
    <p>
      Valem as leis do Brasil. Fica eleito o foro do domicílio do usuário, quando consumidor; nos demais
      casos, o foro de {{ OPERATOR.city }}.
    </p>
    <p class="history">Histórico: 4 de dezembro de 2026, primeira versão; 9 de dezembro de 2026, resumo de
      privacidade atualizado.</p>
  </LegalPage>
</template>
