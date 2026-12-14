const maxPriceAge = 24 * 60 * 60;
let dashboardRequest = 0;
let dashboardKey;
let guideRequest = 0;
let guidePick;

function boardNode(tag, value, className) {
  const element = document.createElement(tag);
  if (value) element.textContent = value;
  if (className) element.className = className;
  return element;
}

function boardButton(label, action, primary = false) {
  const button = boardNode('button', label, primary ? 'primary' : '');
  button.type = 'button';
  button.onclick = async () => {
    button.disabled = true;
    try {
      await action(button);
    } catch (error) {
      const warning = boardNode('p', error.message, 'board-alert');
      warning.setAttribute('role', 'alert');
      button.after(warning);
    } finally {
      button.disabled = false;
    }
  };
  return button;
}

function boardHero(title, text) {
  const card = boardNode('div', '', 'board-card board-hero');
  card.append(boardNode('h3', title), boardNode('p', text));
  return card;
}

function guideSteps(items) {
  const list = boardNode('ol', '', 'board-steps');
  for (const item of items) list.append(boardNode('li', item));
  return list;
}

function dashboardOffline() {
  dashboardKey = undefined;
  ++dashboardRequest;
  ++guideRequest;
  $('#dashboard-content').replaceChildren(boardHero('Reconnect to Anvilbook', 'Make sure the Windows app is still open, then reload this page.'));
  $('#next-content').replaceChildren(boardHero('Reconnect to Anvilbook', 'Open the app again to continue.'));
}

function boardStats(s) {
  const market = s.pricing?.realm;
  const stats = boardNode('div', '', 'board-stats');
  for (const [label, value] of [
    ['Character', s.pinned || s.export?.character || 'No character synced'],
    ['Recipes from WoW', s.export?.recipes ? s.export.recipes.toLocaleString() : 'None synced'],
    ['Market prices', s.price_items ? (market?.updated_at ? `TSM · ${age(market.updated_at)} old` : `${s.price_items.toLocaleString()} priced items`) : 'No prices yet'],
  ]) {
    const card = boardNode('div', '', 'board-card');
    card.append(boardNode('div', label, 'board-stat'), boardNode('div', value, 'board-value'));
    stats.append(card);
  }
  return stats;
}

function boardBlocker(s) {
  if (!s.export?.recipes || (s.pinned && s.pinned !== s.export?.character)) {
    const character = s.pinned || 'the character you want to craft on';
    return {
      title: 'Sync your recipes from WoW.',
      detail: 'Anvilbook has no verified recipes for this character yet. The Crafts table can show estimates in the meantime.',
      steps: [`Log into ${character}.`, 'Open each profession window you want to use, then type /reload in WoW.', 'Return here. The dashboard checks for your recipes automatically.'],
      action: boardButton('Check Export addon', () => showTab('settings')),
    };
  }
  if (!s.price_items) {
    return {
      title: 'Get your realm’s prices.',
      detail: 'Your recipes are synced. Load prices before buying materials.',
      steps: ['Open Settings and verify your TSM region and realm.', 'Refresh market prices, then return to the dashboard.'],
      action: refreshPricesButton(),
    };
  }
}

function refreshPricesButton() {
  return boardButton('Refresh market prices', async () => {
    await api('/api/tsm/refresh', {method: 'POST'});
    dashboardKey = undefined;
    await refreshStatus();
  });
}

function boardPicks(rows, wallet, now) {
  const good = rows.filter(row => row.learned && row.exit === 'sell' &&
    Number.isFinite(row.cost) && row.profit > 0 && row.sold_per_day >= 1 &&
    row.price_updated_at > 0 && now - row.price_updated_at <= maxPriceAge &&
    (wallet == null || row.cost <= wallet));
  good.sort((a, b) => b.profit - a.profit || b.sold_per_day - a.sold_per_day || a.item_id - b.item_id);
  const items = new Set();
  return good.filter(row => {
    if (items.has(row.item_id)) return false;
    items.add(row.item_id);
    return true;
  }).slice(0, 3);
}

async function refreshDashboard(s) {
  const now = Date.now() / 1000;
  const key = JSON.stringify([s.export, s.pinned, s.scans, s.last_import, s.pricing, s.price_items, Math.floor(now / 3600)]);
  if (key === dashboardKey) return;
  dashboardKey = key;
  const request = ++dashboardRequest;
  ++guideRequest;
  guidePick = undefined;
  const dashboard = $('#dashboard-content');
  const next = $('#next-content');
  dashboard.replaceChildren(boardStats(s));
  next.replaceChildren();
  const blocker = boardBlocker(s);
  if (blocker) {
    const dash = boardHero(blocker.title, blocker.detail);
    dash.append(boardButton('Show me the steps', () => showTab('next'), true));
    dashboard.prepend(dash);
    const guide = boardHero(blocker.title, blocker.detail);
    guide.append(guideSteps(blocker.steps), blocker.action);
    next.append(guide);
    return;
  }
  const loading = boardNode('p', 'Checking learned recipes against market prices…', 'note');
  dashboard.prepend(loading);
  try {
    const rows = await api('/api/crafts?verified=true');
    if (request !== dashboardRequest) return;
    loading.remove();
    const wallet = s.export.gold || null;
    const picks = boardPicks(rows, wallet, now);
    if (!picks.length) {
      const wait = boardHero('Hold your gold for now.', 'No verified craft met the checks for profit, a price under 24 hours old, and at least one estimated sale per day. Your recorded gold is also used when available.');
      wait.append(refreshPricesButton(), ' ', boardButton('Explore all crafts', () => showTab('crafts')));
      dashboard.prepend(wait);
      const guide = boardHero('Check prices before spending.', 'Refresh prices or browse the full table to review items that did not make the shortlist.');
      guide.append(refreshPricesButton(), ' ', boardButton('Open Crafts', () => showTab('crafts')));
      next.append(guide);
      return;
    }
    const best = picks[0];
    const hero = boardHero(`Start with one ${best.name}.`, 'Review the exact materials and cost, then check the auction house before making a test batch.');
    hero.append(boardButton('Show me what to buy', () => openGuide(best, s.export.character), true));
    dashboard.prepend(hero);
    const title = boardNode('h3', 'Shortlist');
    const grid = boardNode('div', '', 'board-picks');
    for (const row of picks) {
      const card = boardNode('div', '', 'board-card');
      const rate = new Intl.NumberFormat(undefined, {maximumFractionDigits: 1}).format(row.sold_per_day);
      card.append(boardNode('h3', row.name), boardNode('p', row.profession),
        boardNode('div', `${money(row.profit)} estimated profit per recipe batch`, 'pos'),
        boardNode('p', `${rate} estimated sold/day · price ${age(row.price_updated_at)} old`),
        boardButton('Review one', () => openGuide(row, s.export.character)));
      grid.append(card);
    }
    dashboard.append(title, grid);
    next.replaceChildren(boardHero('Plan one test craft.', 'See which materials to buy before you spend.'));
    next.firstElementChild.append(boardButton(`Check ${best.name}`, () => openGuide(best, s.export.character), true));
  } catch (error) {
    if (request !== dashboardRequest) return;
    loading.remove();
    dashboardKey = undefined;
    dashboard.prepend(boardHero('Could not check crafts.', error.message));
    next.replaceChildren(boardHero('Could not check crafts.', error.message));
  }
}

async function openGuide(row, character) {
  showTab('next');
  const request = ++guideRequest;
  guidePick = row.item_id;
  const target = $('#next-content');
  target.replaceChildren(boardHero(`Checking ${row.name}…`, 'Preparing a shopping list for one item.'));
  try {
    const query = new URLSearchParams({item_id: row.item_id, budget: 0, count: 1, use_bags: 'false', character});
    const plan = await api('/api/plan?' + query);
    if (request !== guideRequest || guidePick !== row.item_id) return;
    const mainStep = plan.steps?.find(step => step.item_id === row.item_id);
    if (!mainStep || !plan.count || plan.profit <= 0) {
      target.replaceChildren(boardHero('Skip this one for now.', 'The current shopping list no longer gives a profitable craft.'));
      return;
    }
    const card = boardHero(`Make one test batch of ${plan.name}.`, 'Check the live auction house before buying. These prices are estimates and the listing may already be gone.');
    const numbers = boardNode('div', '', 'board-summary');
    numbers.append(boardNode('strong', `Materials: ${money(plan.cost)}`),
      boardNode('strong', `Estimated net sale: ${money(plan.revenue)}`),
      boardNode('strong', `Estimated profit: ${money(plan.profit)}`, 'pos'));
    const buys = plan.purchases.map(item => `${item.quantity} × ${item.name} (${money(item.unit_price)} each)`);
    const subs = plan.steps.filter(step => step.item_id !== row.item_id).map(step => step.name);
    const steps = [
      buys.length ? `Check your bags first, then buy any missing materials: ${buys.join('; ')}.` : 'This recipe needs no purchased materials.',
      ...(subs.length ? [`Make the intermediates as needed: ${subs.join(', ')}.`] : []),
      `Craft ${plan.name} ${mainStep.casts === 1 ? 'once' : `${mainStep.casts} times`}. The recipe makes ${mainStep.makes} each time.`,
      'List one at the auction house if the live price still covers your costs after fees. Wait for a sale before making more.',
    ];
    card.append(numbers, guideSteps(steps));
    const links = boardNode('div', '', 'board-secondary');
    links.append(boardButton('Back to dashboard', () => showTab('dashboard')));
    card.append(links);
    target.replaceChildren(card);
  } catch (error) {
    if (request === guideRequest) target.replaceChildren(boardHero('Could not plan this craft.', error.message));
  }
}
