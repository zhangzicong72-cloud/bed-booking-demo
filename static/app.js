/* 预约页交互：只做三件事——切日期、开面板、提交并处理冲突。 */
(function () {
  var dayInput = document.getElementById('day');
  var roomsEl = document.getElementById('rooms');
  var sheet = document.getElementById('sheet');
  var form = document.getElementById('form');
  var title = document.getElementById('sheet-title');
  var errBox = document.getElementById('err');
  var toast = document.getElementById('toast');
  var current = null;

  function day() { return dayInput.value; }

  function chip(text, cls) {
    var s = document.createElement('span');
    s.className = 'chip ' + (cls || 'busy');
    s.textContent = text;
    return s;
  }

  function paintBoard(board) {
    roomsEl.innerHTML = '';
    document.getElementById('s-bookings').textContent = (board.stats || {}).bookings ?? board.rooms.reduce(function (n, r) { return n + r.busy.length; }, 0);
    document.getElementById('s-rooms').textContent = board.rooms.length;

    board.rooms.forEach(function (r) {
      var card = document.createElement('article');
      card.className = 'room' + (r.busy.length ? ' busy-all' : '');
      card.dataset.room = r.id;
      card.dataset.name = r.name;
      card.dataset.cooldown = r.cooldown;

      var hd = document.createElement('div');
      hd.className = 'room-hd';
      hd.innerHTML =
        '<div><h3>' + r.name + '</h3>' +
        '<small>' + (r.floor || '') + ' · 可容纳 ' + r.seats + ' 人 · 结束后整理 ' + r.cooldown + ' 分钟</small></div>' +
        '<span class="dot' + (r.busy.length ? ' busy' : '') + '"></span>';
      card.appendChild(hd);

      var slots = document.createElement('div');
      slots.className = 'slots';
      if (r.busy.length) {
        r.busy.forEach(function (b) {
          slots.appendChild(chip(b[0].slice(11, 16) + '–' + b[1].slice(11, 16) + ' · ' + b[2]));
        });
      } else {
        slots.appendChild(chip('今天还没有人约', 'none'));
      }
      card.appendChild(slots);

      var btn = document.createElement('button');
      btn.className = 'book';
      btn.textContent = '预约这个资源';
      btn.addEventListener('click', function () { openSheet(r); });
      card.appendChild(btn);
      roomsEl.appendChild(card);
    });
  }

  async function reload() {
    var res = await fetch('/api/board?day=' + day());
    paintBoard(await res.json());
  }

  function openSheet(room) {
    current = room;
    title.textContent = '预约 · ' + room.name + ' · ' + day();
    errBox.hidden = true;
    form.start.value = '09:00';
    form.end.value = '10:00';
    sheet.hidden = false;
    document.body.style.overflow = 'hidden';
  }

  function closeSheet() {
    sheet.hidden = true;
    document.body.style.overflow = '';
  }

  function showToast(msg) {
    toast.textContent = msg;
    toast.hidden = false;
    setTimeout(function () { toast.hidden = true; }, 2200);
  }

  sheet.addEventListener('click', function (e) {
    if (e.target.hasAttribute('data-close')) closeSheet();
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && !sheet.hidden) closeSheet();
  });

  dayInput.addEventListener('change', reload);

  form.addEventListener('submit', async function (e) {
    e.preventDefault();
    if (!current) return;
    var body = {
      room_id: current.id,
      day: day(),
      start: form.start.value,
      end: form.end.value,
      owner: form.owner.value.trim()
    };
    var res = await fetch('/api/book', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    });
    var data = await res.json();

    if (res.ok && data.ok) {
      closeSheet();
      showToast('已预约：' + current.name + ' ' + body.start + '–' + body.end);
      paintBoard(data.board);
      return;
    }

    // 冲突：把原因与替代时段一起摆出来，而不是只弹一句"失败"
    errBox.hidden = false;
    errBox.textContent = data.reason + (data.detail ? '（' + data.detail + '）' : '');
    if (data.suggest) {
      var s = document.createElement('span');
      s.className = 'sug';
      s.textContent = '改用 ' + data.suggest.start + '–' + data.suggest.end + ' →';
      s.addEventListener('click', function () {
        form.start.value = data.suggest.start;
        form.end.value = data.suggest.end;
        errBox.hidden = true;
      });
      errBox.appendChild(document.createElement('br'));
      errBox.appendChild(s);
    }
  });

  reload();
})();
