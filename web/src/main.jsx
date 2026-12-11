import React, {useMemo, useState} from 'react';
import {createRoot} from 'react-dom/client';
import source from './classification.json';
import udcSource from './udc.json';
import bbkSource from './bbk.json';
import authorBoundaries from './author-table.json';
import './styles.css';
import './classifier.css';

const {purposes, audiences} = source;
const normalize = value => value.trim().toLowerCase().replaceAll('ё', 'е').replaceAll('й', 'и').replace(/[^а-яъь]/g, '');
const authorRanges = {};
for (const [boundary, code] of authorBoundaries) {
  const word = normalize(boundary);
  if (word) (authorRanges[word[0]] ??= []).push([word, code]);
}

function authorWord(title, authors) {
  const people = authors.split(',').map(x => x.trim()).filter(Boolean);
  if (people.length >= 1 && people.length <= 3) return [people[0].split(/\s+/)[0].split('-')[0], 'по фамилии первого автора (1–3 автора)'];
  return [(title.match(/[А-ЯЁа-яё]+/g) || [])[0] || '', 'по первому слову заглавия (нет автора или 4+ автора)'];
}

function authorMark(title, authors) {
  const [sourceWord, rule] = authorWord(title, authors);
  const word = normalize(sourceWord);
  if (!word || !authorRanges[word[0]]) return ['—', rule];
  if (word === 'толстои') return ['Т53', `${rule}; персональный знак Л. Н. Толстого`];
  const items = authorRanges[word[0]];
  let low = 0, high = items.length;
  while (low < high) { const mid = (low + high) >> 1; if (items[mid][0] <= word) low = mid + 1; else high = mid; }
  let code = items[Math.max(0, low - 1)][1];
  if ('ЗОЧ'.includes(code[0])) code = `${code[0]}-${code.slice(1)}`;
  return [code, `${rule}; определяющее слово: «${sourceWord}»`];
}

function prepare(source) {
  const byCode = Object.fromEntries(source.items.map(item => [item.code, item]));
  const children = {};
  for (const item of source.items) (children[item.parent || 'ROOT'] ??= []).push(item);
  for (const list of Object.values(children)) list.sort((a, b) => a.code.localeCompare(b.code, 'ru', {numeric:true}));
  return {items:source.items, byCode, children};
}

const udcData = prepare(udcSource);
const bbkData = prepare(bbkSource);

function pathFor(data, code) {
  const path = [];
  let current = data.byCode[code];
  while (current) { path.unshift(current.code); current = current.parent ? data.byCode[current.parent] : null; }
  return path;
}

function labelOf(item) { return `${item.code} — ${item.label}`; }
function Field({label, children}) { return <label className="field"><span>{label}</span>{children}</label>; }

function ClassifierPicker({name, data, count, path, setPath}) {
  const [query, setQuery] = useState('');
  const results = useMemo(() => {
    const q = query.trim().toLocaleLowerCase('ru');
    if (q.length < 2) return [];
    return data.items.filter(item => `${item.code} ${item.label}`.toLocaleLowerCase('ru').includes(q)).slice(0, 20);
  }, [query, data]);
  const levels = [];
  let parent = 'ROOT';
  for (let level = 0; level < 12; level++) {
    const options = data.children[parent] || [];
    if (!options.length) break;
    levels.push({parent, options, value:path[level] || ''});
    if (!path[level]) break;
    parent = path[level];
  }
  const selected = path.length ? data.byCode[path[path.length - 1]] : null;
  return <section className="classifier-picker">
    <div className="picker-title"><b>{name}</b><span>{count.toLocaleString('ru-RU')} рубрик</span></div>
    <Field label={`Поиск по ${name} — коду или названию`}><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Начните вводить код или тему" /></Field>
    {results.length > 0 && <div className="search-results">{results.map(item => <button type="button" key={item.code} onClick={() => {setPath(pathFor(data,item.code)); setQuery('');}}><b>{item.code}</b><span>{item.label}</span></button>)}</div>}
    {levels.map((entry, index) => <Field key={`${entry.parent}-${index}`} label={`${name}: уровень ${index + 1}`}><select value={entry.value} onChange={e => setPath([...path.slice(0,index), e.target.value].filter(Boolean))}><option value="">Выберите рубрику</option>{entry.options.map(item => <option value={item.code} key={item.code}>{labelOf(item)}</option>)}</select></Field>)}
    {selected && <div className="selected-code"><span>Выбранный индекс</span><strong>{selected.code}</strong><p>{selected.label}</p></div>}
  </section>;
}

function App() {
  const [title, setTitle] = useState('');
  const [authors, setAuthors] = useState('');
  const [purpose, setPurpose] = useState(Object.keys(purposes)[0]);
  const [audience, setAudience] = useState(Object.keys(audiences)[0]);
  const [udcPath, setUdcPath] = useState([]);
  const [bbkPath, setBbkPath] = useState([]);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [about, setAbout] = useState(false);

  function calculate(e) {
    e.preventDefault();
    if (!title.trim() || !udcPath.length || !bbkPath.length) { setError('Введите название и выберите рубрики УДК и ББК.'); return; }
    const baseUdc = udcPath.at(-1), baseBbk = bbkPath.at(-1);
    const [purposeUdc, purposeBbk] = purposes[purpose];
    const [audienceUdc, audienceBbk] = audiences[audience];
    const [mark, rule] = authorMark(title, authors);
    setError(''); setResult({udc:baseUdc + audienceUdc + purposeUdc, bbk:baseBbk + purposeBbk + audienceBbk, mark, rule});
  }

  const udcLabels = udcPath.map(code => labelOf(udcData.byCode[code]));
  const bbkLabels = bbkPath.map(code => labelOf(bbkData.byCode[code]));
  const fullResult = result ? `Название: ${title}\nАвторы: ${authors || 'не указаны'}\nПуть УДК: ${udcLabels.join(' → ')}\nПуть ББК: ${bbkLabels.join(' → ')}\nУДК: ${result.udc}\nББК: ${result.bbk}\nАвторский знак: ${result.mark}\n${result.rule}` : '';
  const shortResult = result ? `УДК ${result.udc}\nББК ${result.bbk}\n${result.mark}\nАвторы: ${authors || 'не указаны'}\n${title}` : '';
  const copy = value => navigator.clipboard.writeText(value);
  const download = () => { const blob=new Blob([fullResult],{type:'text/plain;charset=utf-8'}); const link=document.createElement('a'); link.href=URL.createObjectURL(blob); link.download='классификация-книги.txt'; link.click(); URL.revokeObjectURL(link.href); };

  return <>
    <header><div className="brand"><span className="book" aria-hidden="true">▯</span><h1>Классификатор книги</h1></div><button className="text-button" onClick={() => setAbout(true)}>О методике</button></header>
    <main>
      <form className="form" onSubmit={calculate}>
        <Field label="Название книги"><input value={title} onChange={e => setTitle(e.target.value)} placeholder="Например: Математические приключения" /></Field>
        <Field label="Авторы"><input value={authors} onChange={e => setAuthors(e.target.value)} placeholder="Деич Б., Деич М." /></Field>
        <Field label="Целевое назначение"><select value={purpose} onChange={e => setPurpose(e.target.value)}>{Object.keys(purposes).map(x => <option key={x}>{x}</option>)}</select></Field>
        <Field label="Читательское назначение"><select value={audience} onChange={e => setAudience(e.target.value)}>{Object.keys(audiences).map(x => <option key={x}>{x}</option>)}</select></Field>
        <div className="topic-divider">Классификационные рубрики</div>
        <ClassifierPicker name="УДК" data={udcData} count={udcSource.count} path={udcPath} setPath={setUdcPath}/>
        <ClassifierPicker name="ББК" data={bbkData} count={bbkSource.count} path={bbkPath} setPath={setBbkPath}/>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary" type="submit">Сформировать индексы</button>
      </form>
      <section className={`result ${result ? 'ready' : ''}`} aria-live="polite">
        <h2>Результат</h2>
        {!result ? <div className="empty"><p>Выберите рубрики УДК и ББК.</p><span>Доступны поиск и поэтапное раскрытие классификаций.</span></div> : <>
          <Code label="УДК" value={result.udc}/><Code label="ББК" value={result.bbk}/><Code label="Авторский знак" value={result.mark}/>
          <h3>Путь УДК</h3><Path items={udcLabels}/><h3>Путь ББК</h3><Path items={bbkLabels}/>
          <p className="rule">{result.rule}</p>
          <div className="actions"><button onClick={() => copy(fullResult)}>Копировать полный</button><button onClick={() => copy(shortResult)}>Копировать краткий</button><button onClick={download}>Скачать полный</button></div>
        </>}
      </section>
    </main>
    <footer>ⓘ&nbsp;&nbsp;Извлечено из предоставленных сокращённых таблиц: {udcSource.count.toLocaleString('ru-RU')} рубрик УДК и {bbkSource.count.toLocaleString('ru-RU')} рубрик ББК. Требуется проверка специалиста.</footer>
    {about && <div className="modal-backdrop" onClick={() => setAbout(false)}><div className="modal" role="dialog" aria-modal="true" onClick={e => e.stopPropagation()}><button className="close" onClick={() => setAbout(false)} aria-label="Закрыть">×</button><h2>О методике</h2><p>Рубрикаторы автоматически извлечены из двух предоставленных PDF: {udcSource.count.toLocaleString('ru-RU')} записей УДК и {bbkSource.count.toLocaleString('ru-RU')} записей ББК.</p><p>УДК и ББК выбираются независимо, поскольку их деревья не являются взаимно-однозначными. Документальные определители добавляются после тематического индекса.</p><p>Авторский знак рассчитывается локально по 2493 диапазонам открытой двузначной таблицы Л. Б. Хавкиной.</p></div></div>}
  </>;
}

function Path({items}) { return <ol className="path">{items.map((item,index) => <li key={`${item}-${index}`}><span>{item}</span></li>)}</ol>; }
function Code({label, value}) { return <div className="code"><span>{label}</span><strong>{value}</strong></div>; }
createRoot(document.getElementById('root')).render(<App/>);
