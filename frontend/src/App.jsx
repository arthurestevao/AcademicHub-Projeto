import { useState, useEffect } from 'react';
import { api } from './api';
import logo from './academichub-logo.png';
import sacc from './sacc-logo.png';
import bannerPrincipal from './banner-principal.webp';

const categorias = ['Palestra', 'Minicurso', 'Jogos'];
const atividadeVazia = {
  titulo: '', categoria: 'Palestra', descricao: '', local: '',
  inicio: '', vagas: 20, carga_horaria: 2, banner: ''
};

function Login({ entrar }) {
  const [cadastro, setCadastro] = useState(false);
  const [nome, setNome] = useState('');
  const [email, setEmail] = useState('');
  const [senha, setSenha] = useState('');
  const [erro, setErro] = useState('');

  async function enviar(e) {
    e.preventDefault();
    setErro('');
    try {
      if (cadastro) {
        await api('/cadastro', 'POST', { nome, email, senha });
      }
      const usuario = await api('/login', 'POST', { email, senha });
      entrar(usuario);
    } catch (e) {
      setErro(e.message);
    }
  }

  return <main className="login">
    <section className="intro">
      <img src={sacc} alt="V SACC" />
      <p>Faculdade Católica da Paraíba</p>
      <p>Semana Acadêmica de Ciência da Computação</p>
    </section>
    <section className="loginbox">
      <form onSubmit={enviar}>
        <img className="logo" src={logo} alt="AcademicHub" />
        <h1>{cadastro ? 'Crie sua conta' : 'Acesse sua conta'}</h1>
        {cadastro && <label>Nome<input required value={nome} onChange={e => setNome(e.target.value)} /></label>}
        <label>E-mail<input type="email" required value={email} onChange={e => setEmail(e.target.value)} /></label>
        <label>Senha<input type="password" required value={senha} onChange={e => setSenha(e.target.value)} /></label>
        {erro && <p className="erro">{erro}</p>}
        <button>{cadastro ? 'Cadastrar' : 'Entrar'}</button>
        <button className="secundario" type="button" onClick={() => { setCadastro(!cadastro); setErro(''); }}>
          {cadastro ? 'Já tenho conta' : 'Não tem conta? Cadastre-se'}
        </button>
      </form>
    </section>
  </main>;
}

function Formulario({ atividade, salvar, fechar }) {
  const [dados, setDados] = useState(atividade || atividadeVazia);
  const [erroImagem, setErroImagem] = useState('');
  const [lendo, setLendo] = useState(false);

  function mudar(e) {
    setDados({ ...dados, [e.target.name]: e.target.value });
  }

  function escolherBanner(e) {
    const arquivo = e.target.files[0];
    if (!arquivo) return;
    setErroImagem('');
    if (!['image/png', 'image/jpeg', 'image/webp'].includes(arquivo.type) || arquivo.size > 2 * 1024 * 1024) {
      setErroImagem('Escolha uma imagem PNG, JPG ou WebP de até 2 MB.');
      e.target.value = '';
      return;
    }
    const leitor = new FileReader();
    setLendo(true);
    leitor.onload = () => {
      setDados(atual => ({ ...atual, banner: leitor.result }));
      setLendo(false);
    };
    leitor.onerror = () => {
      setErroImagem('Não foi possível ler a imagem.');
      setLendo(false);
    };
    leitor.readAsDataURL(arquivo);
    e.target.value = '';
  }

  return <form className="painel formulario" onSubmit={e => { e.preventDefault(); salvar(dados); }}>
    <h2>{atividade ? 'Editar atividade' : 'Nova atividade'}</h2>
    <label>Banner da atividade (opcional)
      <input type="file" accept="image/png,image/jpeg,image/webp" onChange={escolherBanner} disabled={lendo} />
    </label>
    <small>PNG, JPG ou WebP · até 2 MB · recomendado 1200 × 675 px</small>
    {erroImagem && <p className="erro">{erroImagem}</p>}
    {dados.banner && <div><img className="previa-banner" src={dados.banner} alt="Banner selecionado" />
      <button type="button" className="secundario" disabled={lendo} onClick={() => setDados({ ...dados, banner: '' })}>Remover banner</button>
    </div>}
    <label>Título<input name="titulo" required value={dados.titulo} onChange={mudar} /></label>
    <label>Categoria<select name="categoria" value={dados.categoria} onChange={mudar}>
      {categorias.map(c => <option key={c}>{c}</option>)}
    </select></label>
    <label>Local<input name="local" required value={dados.local} onChange={mudar} /></label>
    <label>Data e horário<input name="inicio" type="datetime-local" required value={dados.inicio} onChange={mudar} /></label>
    <label>Vagas<input name="vagas" type="number" min="1" required value={dados.vagas} onChange={mudar} /></label>
    <label>Carga horária<input name="carga_horaria" type="number" min="1" required value={dados.carga_horaria} onChange={mudar} /></label>
    <label>Descrição<textarea name="descricao" value={dados.descricao} onChange={mudar} /></label>
    <div className="acoes"><button disabled={lendo}>Salvar</button><button type="button" className="secundario" onClick={fechar}>Cancelar</button></div>
  </form>;
}

export default function App() {
  const [usuario, setUsuario] = useState(null);
  const [carregando, setCarregando] = useState(true);
  const [atividades, setAtividades] = useState([]);
  const [minhas, setMinhas] = useState([]);
  const [filtro, setFiltro] = useState('Todas');
  const [pagina, setPagina] = useState('home');
  const [formulario, setFormulario] = useState(false);
  const [editando, setEditando] = useState(null);
  const [lista, setLista] = useState(null);
  const [mensagem, setMensagem] = useState('');
  const [erro, setErro] = useState('');
  const admin = usuario && usuario.tipo === 'admin';

  useEffect(() => {
    api('/usuario').then(setUsuario).catch(() => setUsuario(null)).finally(() => setCarregando(false));
  }, []);

  async function carregar() {
    setAtividades(await api('/atividades'));
    if (usuario.tipo === 'estudante') {
      setMinhas(await api('/minhas-inscricoes'));
    }
  }

  useEffect(() => {
    if (usuario) carregar().catch(e => setErro(e.message));
  }, [usuario]);

  async function executar(acao, sucesso) {
    setErro('');
    setMensagem('');
    try {
      await acao();
      await carregar();
      setMensagem(sucesso);
    } catch (e) {
      setErro(e.message);
    }
  }

  async function salvar(dados) {
    await executar(async () => {
      if (editando) await api('/atividades/' + editando.id, 'PUT', dados);
      else await api('/atividades', 'POST', dados);
      setFormulario(false);
    }, 'Atividade salva.');
  }

  async function verInscritos(a) {
    setErro('');
    setMensagem('');
    setFormulario(false);
    setLista(null);
    setPagina('inscritos');
    try {
      if (a) {
        const pessoas = await api('/atividades/' + a.id + '/inscritos');
        setLista({ titulo: a.titulo, pessoas });
      } else {
        const pessoas = await api('/inscritos');
        setLista({ titulo: 'Todas as atividades', pessoas });
      }
    } catch (e) { setErro(e.message); }
  }

  async function sair() {
    try {
      await api('/logout', 'POST');
      setUsuario(null);
      setAtividades([]);
      setMinhas([]);
      setLista(null);
      setFormulario(false);
      setPagina('home');
      setErro('');
      setMensagem('');
    } catch (e) { setErro(e.message); }
  }

  if (carregando) return <p className="aviso">Carregando...</p>;
  if (!usuario) return <Login entrar={setUsuario} />;

  const visiveis = atividades.filter(a =>
    (filtro === 'Todas' || a.categoria === filtro) &&
    (pagina !== 'minhas' || minhas.some(i => i.atividade_id === a.id)) &&
    (pagina !== 'certificados' || (a.concluida && minhas.some(i => i.atividade_id === a.id && i.presente)))
  );

  return <>
    <header><img className="logo" src={logo} alt="AcademicHub" />
      <nav><button className="secundario" onClick={() => { setPagina('home'); setFiltro('Todas'); setLista(null); setFormulario(false); }}>Home</button>
        {admin && <button className="secundario" onClick={() => verInscritos()}>Inscritos</button>}
        {!admin && <button className="secundario" onClick={() => { setPagina('minhas'); setFiltro('Todas'); carregar().catch(e => setErro(e.message)); }}>Minhas inscrições</button>}
        {!admin && <button className="secundario" onClick={() => { setPagina('certificados'); setFiltro('Todas'); carregar().catch(e => setErro(e.message)); }}>Certificados</button>}
      </nav>
      <span>{usuario.nome} · {admin ? 'Administrador' : 'Estudante'}</span>
      <button className="secundario" onClick={sair}>Sair</button>
    </header>
    <main className="conteudo">
      {pagina === 'inscritos' && admin ? <section className="painel">
        <div className="linha"><h2>Inscritos</h2><button className="secundario" onClick={() => verInscritos()}>Ver todos / Atualizar</button></div>
        {erro && <p className="erro" role="alert">{erro}</p>}
        {lista && <>
          <p>{lista.titulo} · {lista.pessoas.length} inscrição(ões)</p>
          {lista.pessoas.length === 0 ? <p>Nenhum participante inscrito.</p> : <table>
            <thead><tr><th>Nome</th><th>E-mail</th><th>Atividade</th><th>Presença</th></tr></thead>
            <tbody>{lista.pessoas.map(p => <tr key={p.id || p.email}><td>{p.nome}</td><td>{p.email}</td><td>{p.atividade || lista.titulo}</td><td>{p.presente ? 'Confirmada' : 'Pendente'}</td></tr>)}</tbody>
          </table>}
        </>}
        {!lista && !erro && <p>Carregando inscritos...</p>}
      </section> : <>
      {pagina === 'home' && <img className="banner-principal" src={bannerPrincipal} alt="V SACC — Semana Acadêmica de Ciência da Computação, 24 a 27 de novembro de 2026" />}
      <div className="linha"><h2>{pagina === 'certificados' ? 'Meus certificados' : pagina === 'minhas' ? 'Minhas inscrições' : 'Programação'}</h2>
        {admin && <button onClick={() => { setEditando(null); setFormulario(true); setLista(null); }}>+ Nova atividade</button>}
      </div>
      {erro && <p className="erro" role="alert">{erro}</p>}
      {mensagem && <p className="sucesso">{mensagem}</p>}
      {formulario && <Formulario key={editando ? editando.id : 'nova'} atividade={editando} salvar={salvar} fechar={() => setFormulario(false)} />}
      {pagina !== 'certificados' && <div className="acoes filtros">{['Todas', ...categorias].map(c => <button key={c} className={filtro === c ? '' : 'secundario'} onClick={() => setFiltro(c)}>{c}</button>)}</div>}
      <section className="cards">
        {visiveis.map(a => {
          const inscricao = minhas.find(i => i.atividade_id === a.id);
          return <article className="painel card" key={a.id}>
          {a.banner && <img className="banner-atividade" src={a.banner} alt={a.titulo} />}
          <div className="categoria">{a.categoria}</div><h3>{a.titulo}</h3>
          <p>{a.descricao}</p><p>{new Date(a.inicio).toLocaleString('pt-BR')} · {a.local}</p>
          <p>{a.carga_horaria}h · {a.vagas_disponiveis} de {a.vagas} vagas disponíveis</p>
          {a.concluida && <p><strong>Atividade concluída</strong></p>}
          {admin && a.token && !a.concluida && <p>Código de presença: <strong>{a.token}</strong><br /><small>Válido até {new Date(a.token_validade).toLocaleTimeString('pt-BR')}</small></p>}
          {pagina === 'certificados' ? <a className="baixar" href={'/api/certificados/' + a.id}>Baixar certificado PDF</a> : admin ? <div className="acoes">
            <button className="secundario" disabled={a.concluida} onClick={() => { setEditando(a); setFormulario(true); setLista(null); window.scrollTo(0, 0); }}>Editar</button>
            <button className="secundario" onClick={() => { if (window.confirm('Excluir atividade?')) executar(() => api('/atividades/' + a.id, 'DELETE'), 'Atividade excluída.'); }}>Excluir</button>
            <button onClick={() => { setFormulario(false); verInscritos(a); window.scrollTo(0, 0); }}>Ver inscritos</button>
            {!a.concluida && <>
              <button onClick={() => executar(() => api('/atividades/' + a.id + '/token', 'POST'), 'Código gerado. Válido por 15 minutos.')}>Gerar token</button>
              <button className="secundario" onClick={() => { if (window.confirm('Concluir atividade e liberar certificados?')) executar(() => api('/atividades/' + a.id + '/concluir', 'POST'), 'Atividade concluída.'); }}>Concluir</button>
            </>}
          </div> : inscricao ? <div className="acoes">
            {inscricao.presente ? <p>Presença confirmada.</p> : !a.concluida && <button onClick={() => {
              const token = window.prompt('Digite o código de presença de 6 dígitos:');
              if (token) executar(() => api('/atividades/' + a.id + '/presenca', 'POST', { token: token.trim() }), 'Presença confirmada.');
            }}>Confirmar presença</button>}
            {!inscricao.presente && !a.concluida && <button className="secundario" onClick={() => executar(() => api('/inscricoes/' + a.id, 'DELETE'), 'Inscrição cancelada.')}>Cancelar inscrição</button>}
            {a.concluida && !inscricao.presente && <p>Presença não confirmada.</p>}
          </div> : <button disabled={a.concluida || a.vagas_disponiveis <= 0} onClick={() => executar(() => api('/inscricoes/' + a.id, 'POST'), 'Inscrição realizada.')}>{a.concluida ? 'Encerrada' : a.vagas_disponiveis <= 0 ? 'Sem vagas' : 'Inscrever-se'}</button>}
        </article>;
        })}
      </section>
      {visiveis.length === 0 && <p>{pagina === 'certificados' ? 'Nenhum certificado liberado. Confirme a presença e aguarde a conclusão da atividade.' : 'Nenhuma atividade encontrada.'}</p>}
      </>}
    </main>
  </>;
}
