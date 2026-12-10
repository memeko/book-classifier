import React, {useMemo, useState} from 'react';
import {createRoot} from 'react-dom/client';
import source from './classification.json';
import authorBoundaries from './author-table.json';
import './styles.css';

const {classification, purposes, audiences} = source;

const normalize = value => value.trim().toLowerCase().replaceAll('ё', 'е').replaceAll('й', 'и').replace(/[^а-яъь]/g, '');
const ranges = {};
for (const [boundary, code] of authorBoundaries) {
  const word = normalize(boundary);
  if (!word) continue;
  (ranges[word[0]] ??= []).push([word, code]);
}

function authorWord(title, authors) {
  const people = authors.split(',').map(x => x.trim()).filter(Boolean);
  if (people.length >= 1 && people.length <= 3) {
    return [people[0].split(/\s+/)[0].split('-')[0], 'по фамилии первого автора (1–3 автора)'];
  }
  const words = title.match(/[А-ЯЁа-яё]+/g) || [];
  return [words[0] || '', 'по первому слову заглавия (нет автора или 4+ автора)'];
}

function authorMark(title, authors) {
  const [sourceWord, rule] = authorWord(title, authors);
  const word = normalize(sourceWord);
  if (!word || !ranges[word[0]]) return ['—', rule];
  if (word === 'толстои') return ['Т53', `${rule}; персональный знак Л. Н. Толстого`];
  const items = ranges[word[0]];
  let low = 0, high = items.length;
  while (low < high) {
    const mid = (low + high) >> 1;
    if (items[mid][0] <= word) low = mid + 1; else high = mid;
  }
  let code = items[Math.max(0, low - 1)][1];
  if ('ЗОЧ'.includes(code[0])) code = `${code[0]}-${code.slice(1)}`;
  return [code, `${rule}; определяющее слово: «${sourceWord}»`];
}

function Field({label, children}) { return <label className="field"><span>{label}</span>{children}</label>; }

function App() {
  const sections = Object.keys(classification);
  const [title, setTitle] = useState('');
  const [authors, setAuthors] = useState('');
  const [purpose, setPurpose] = useState(Object.keys(purposes)[0]);
  const [audience, setAudience] = useState(Object.keys(audiences)[0]);
  const [section, setSection] = useState('');
  const [direction, setDirection] = useState('');
  const [subject, setSubject] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [about, setAbout] = useState(false);
  const directions = useMemo(() => section ? Object.keys(classification[section]) : [], [section]);
  const subjects = useMemo(() => section && direction ? Object.keys(classification[section][direction]) : [], [section, direction]);

  function calculate(e) {
    e.preventDefault();
    if (!title.trim() || !section || !direction || !subject) {
      setError('Введите название и последовательно выберите все три уровня тематики.'); return;
    }
    setError('');
    const [baseUdc, baseBbk] = classification[section][direction][subject];
    const [purposeUdc, purposeBbk] = purposes[purpose];
    const [audienceUdc, audienceBbk] = audiences[audience];
    const [mark, rule] = authorMark(title, authors);
    setResult({udc: baseUdc + audienceUdc + purposeUdc, bbk: baseBbk + purposeBbk + audienceBbk, mark, rule});
  }

  const fullResult = result ? `Название: ${title}\nАвторы: ${authors || 'не указаны'}\nПуть: ${section} → ${direction} → ${subject}\nУДК: ${result.udc}\nББК: ${result.bbk}\nАвторский знак: ${result.mark}\n${result.rule}` : '';
  const shortResult = result ? `УДК ${result.udc}\nББК ${result.bbk}\n${result.mark}\nАвторы: ${authors || 'не указаны'}\n${title}` : '';
  const copy = async value => { await navigator.clipboard.writeText(value); };
  const download = () => {
    const blob = new Blob([fullResult], {type:'text/plain;charset=utf-8'});
    const link = document.createElement('a'); link.href = URL.createObjectURL(blob);
    link.download = 'классификация-книги.txt'; link.click(); URL.revokeObjectURL(link.href);
  };

  return <>
    <header><div className="brand"><span className="book" aria-hidden="true">▯</span><h1>Классификатор книги</h1></div><button className="text-button" onClick={() => setAbout(true)}>О методике</button></header>
    <main>
      <form className="form" onSubmit={calculate}>
        <Field label="Название книги"><input value={title} onChange={e => setTitle(e.target.value)} placeholder="Например: Программирование на Python" /></Field>
        <Field label="Авторы"><input value={authors} onChange={e => setAuthors(e.target.value)} placeholder="Иванов А. С., Петрова Е. Н." /></Field>
        <Field label="Целевое назначение"><select value={purpose} onChange={e => setPurpose(e.target.value)}>{Object.keys(purposes).map(x => <option key={x}>{x}</option>)}</select></Field>
        <Field label="Читательское назначение"><select value={audience} onChange={e => setAudience(e.target.value)}>{Object.keys(audiences).map(x => <option key={x}>{x}</option>)}</select></Field>
        <div className="topic-divider">Уточнение тематики</div>
        <Field label="Раздел знаний"><select value={section} onChange={e => {setSection(e.target.value); setDirection(''); setSubject('');}}><option value="">Выберите раздел</option>{sections.map(x => <option key={x}>{x}</option>)}</select></Field>
        <Field label="Направление"><select value={direction} disabled={!section} onChange={e => {setDirection(e.target.value); setSubject('');}}><option value="">Выберите направление</option>{directions.map(x => <option key={x}>{x}</option>)}</select></Field>
        <Field label="Точная тема"><select value={subject} disabled={!direction} onChange={e => setSubject(e.target.value)}><option value="">Выберите точную тему</option>{subjects.map(x => <option key={x}>{x}</option>)}</select></Field>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary" type="submit">Сформировать индексы</button>
      </form>
      <section className={`result ${result ? 'ready' : ''}`} aria-live="polite">
        <h2>Результат</h2>
        {!result ? <div className="empty"><p>Заполните сведения и выберите точную тему.</p><span>Здесь появятся УДК, ББК и авторский знак.</span></div> : <>
          <Code label="УДК" value={result.udc}/><Code label="ББК" value={result.bbk}/><Code label="Авторский знак" value={result.mark}/>
          <h3>Путь классификации</h3>
          <ol className="path"><li><b>Раздел знаний</b><span>{section}</span></li><li><b>Направление</b><span>{direction}</span></li><li><b>Точная тема</b><span>{subject}</span></li></ol>
          <p className="rule">{result.rule}</p>
          <div className="actions"><button onClick={() => copy(fullResult)}>Копировать полный</button><button onClick={() => copy(shortResult)}>Копировать краткий</button><button onClick={download}>Скачать полный</button></div>
        </>}
      </section>
    </main>
    <footer>ⓘ&nbsp;&nbsp;Предварительная классификация по открытому сокращённому набору. Перед выпуском требуется проверка специалиста.</footer>
    {about && <div className="modal-backdrop" onClick={() => setAbout(false)}><div className="modal" role="dialog" aria-modal="true" onClick={e => e.stopPropagation()}><button className="close" onClick={() => setAbout(false)} aria-label="Закрыть">×</button><h2>О методике</h2><p>Тематика определяется по открытому сокращённому набору. Назначение добавляет документальные определители УДК и типовые деления ББК.</p><p>Для учебных пособий различаются начальная школа, средняя общеобразовательная школа, СПО, вуз и курсовая система.</p><p>Авторский знак рассчитывается локально по 2493 диапазонам открытой двузначной таблицы Л. Б. Хавкиной.</p><p>Программа не заменяет проверку по официальным полным таблицам ВИНИТИ РАН и РГБ.</p></div></div>}
  </>;
}

function Code({label, value}) { return <div className="code"><span>{label}</span><strong>{value}</strong></div>; }
createRoot(document.getElementById('root')).render(<App/>);
