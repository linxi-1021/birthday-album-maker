(() => {
  const {model, actions} = DATA.companion;
  const el = id => document.getElementById(id);
  if (model) {
    const panel = el('companion-model'); panel.hidden = false;
    el('open-model').onclick = event => {
      const frame = document.createElement('iframe'); frame.title = '可旋转的三维手办';
      frame.src = model.viewer; panel.append(frame); event.currentTarget.hidden = true; frame.focus();
    };
  }
  if (!actions.length) return;
  el('companion-actions').hidden = false;
  const img = el('action-image'), play = el('action-play'), choices = el('action-choices');
  let selected, playing;
  function display(active) {
    playing = active; img.src = playing ? selected.src : selected.poster;
    img.alt = selected.title + (playing ? '（播放中）' : '（静帧）');
    play.textContent = playing ? '停止动作' : '播放动作'; play.setAttribute('aria-pressed', String(playing));
  }
  actions.forEach(action => {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'chip'; b.textContent = action.title;
    b.onclick = () => { selected = action; [...choices.children].forEach(x => x.setAttribute('aria-pressed', String(x === b))); display(false); };
    choices.append(b);
  });
  choices.firstElementChild.click(); play.onclick = () => display(!playing);
})();
