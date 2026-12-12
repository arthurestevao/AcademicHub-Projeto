export async function api(caminho, metodo = 'GET', dados) {
  const opcoes = {
    method: metodo,
    headers: { 'Content-Type': 'application/json', 'X-AcademicHub': 'web' }
  };
  if (dados !== undefined) {
    opcoes.body = JSON.stringify(dados);
  }
  const resposta = await fetch('/api' + caminho, opcoes);
  if (!resposta.headers.get('content-type')?.includes('application/json')) {
    throw new Error('Erro! Confira se o Flask está rodando na porta 5000.');
  }
  const resultado = await resposta.json();
  if (!resposta.ok) {
    throw new Error(resultado.erro || 'Erro na requisição.');
  }
  return resultado;
}
