// 在这里添加您的自定义脚本
let totalEpic = 0;
let totalLegendary = 0;
let totalMythic = 0;
let limit_drop = 0;
let lastData = null;

function renderData() {
  if (!lastData) return;

  const limitedDropCheckbox = document.getElementById('limited-drop-checkbox');
  limit_drop = limitedDropCheckbox.checked ? 0 : 2;

  totalEpic = 0;
  totalLegendary = 0;
  totalMythic = 0;
  totalBallEpic = [0,0,0];
  totalBallLegendary = [0,0,0];
  totalBallMythic = [0,0,0];
  
  const tableBody = document.getElementById('hero-table-body');
  tableBody.innerHTML = '';

  const heroes = lastData.player.units;

  heroes.forEach(hero => {
    const row = document.createElement('tr');
    
    const heroName = hero_name_map[hero.id] || hero.id;
    const heroType = type_name_map[hero_type_map[hero.id]] || "未知";

    let shardsToEpic = 0;
    let shardsToLegendary = 0;
    let shardsToMythic = 0;
    let ballToEpic = 0;
    let ballToLegendary = 0;
    let ballToMythic = 0;

    if (hero_type_map[hero.id] >= limit_drop) {
      shardsToEpic = get_shards_to_rank(rank_e, hero.progressionIndex, hero.shards);
      shardsToLegendary = get_shards_to_rank(rank_l, hero.progressionIndex, hero.shards);
      shardsToMythic = get_shards_to_rank(rank_m, hero.progressionIndex, hero.shards);
    }

    totalEpic += shardsToEpic;
    totalLegendary += shardsToLegendary;
    totalMythic += shardsToMythic;

    if( hero_type_map[hero.id] !== -1) {
        if (hero.progressionIndex < rank_e) {
            ballToEpic += ball_e;
        }
        if (hero.progressionIndex < rank_l) {
            ballToLegendary += ball_l[0];
        }
        if (hero.progressionIndex < rank_m) {
            let i = hero.progressionIndex;
            if (i < rank_l) {
                i = rank_l - 1;
            }
            for (; i < rank_m; i++) {
                ballToMythic += ball_l[i - rank_l + 1];
            }
        }
    }
    totalBallEpic[hero_orb_map[hero.id]] += ballToEpic;
    totalBallLegendary[hero_orb_map[hero.id]] += ballToLegendary;
    totalBallMythic[hero_orb_map[hero.id]] += ballToMythic;

    row.innerHTML = `
      <td>${heroName}</td>
      <td>${heroType}</td>
      <td>${shardsToEpic}</td>
      <td>${ballToEpic}</td>
      <td>${shardsToLegendary}</td>
      <td>${ballToLegendary}</td>
      <td>${shardsToMythic}</td>
      <td>${ballToMythic}</td>
    `;
    tableBody.appendChild(row);
  });
  
  const totalRow = document.createElement('tr');
  totalRow.innerHTML = `
    <td><strong>总计</strong></td>
    <td></td>
    <td><strong>${totalEpic}</strong></td>
    <td><strong>${totalBallEpic.join(',')}</strong></td>
    <td><strong>${totalLegendary}</strong></td>
    <td><strong>${totalBallLegendary.join(',')}</strong></td>
    <td><strong>${totalMythic}</strong></td>
    <td><strong>${totalBallMythic.join(',')}</strong></td>
  `;
  tableBody.appendChild(totalRow);
}

function showInventory() {
    const inventory = document.getElementById('hero-inventory');
    const orbs0 = document.createElement('tr');
    orbs0.innerHTML = `
        <td><strong>帝国球</strong></td>
        <td>罕见</td>
        <td>${lastData.player.inventory.orbs.Imperial[0].amount}</td>
        <td>稀有</td>
        <td>${lastData.player.inventory.orbs.Imperial[1].amount}</td>
        <td>史诗</td>
        <td>${lastData.player.inventory.orbs.Imperial[2].amount}</td>
        <td>传说</td>
        <td>${lastData.player.inventory.orbs.Imperial[3].amount}</td>
        <td>神话</td>
        <td>${lastData.player.inventory.orbs.Imperial[4].amount}</td>
    `;
    inventory.appendChild(orbs0);
    const orbs1 = document.createElement('tr');
    orbs1.innerHTML = `
        <td><strong>异形球</strong></td>
        <td>罕见</td>
        <td>${lastData.player.inventory.orbs.Xenos[0].amount}</td>
        <td>稀有</td>
        <td>${lastData.player.inventory.orbs.Xenos[1].amount}</td>
        <td>史诗</td>
        <td>${lastData.player.inventory.orbs.Xenos[2].amount}</td>
        <td>传说</td>
        <td>${lastData.player.inventory.orbs.Xenos[3].amount}</td>
        <td>神话</td>
        <td>${lastData.player.inventory.orbs.Xenos[4].amount}</td>
    `;
    inventory.appendChild(orbs1);
    const orbs2 = document.createElement('tr');
    orbs2.innerHTML = `
        <td><strong>混沌球</strong></td>
        <td>罕见</td>
        <td>${lastData.player.inventory.orbs.Chaos[0].amount}</td>
        <td>稀有</td>
        <td>${lastData.player.inventory.orbs.Chaos[1].amount}</td>
        <td>史诗</td>
        <td>${lastData.player.inventory.orbs.Chaos[2].amount}</td>
        <td>传说</td>
        <td>${lastData.player.inventory.orbs.Chaos[3].amount}</td>
        <td>神话</td>
        <td>${lastData.player.inventory.orbs.Chaos[4].amount}</td>
    `;
    inventory.appendChild(orbs2);
}

document.addEventListener("DOMContentLoaded", function() {
  const limitedDropCheckbox = document.getElementById('limited-drop-checkbox');
  if (limitedDropCheckbox) {
      limitedDropCheckbox.addEventListener('change', renderData);
  }

  if (typeof file !== 'undefined') {
      fetch(file)
          .then(response => response.json())
          .then(data => {
              lastData = data;
              renderData();
          })
          .catch(error => console.error('Error loading hero data from file:', error));
  }

  const queryButton = document.getElementById('query-button');
  if (queryButton) {
      queryButton.addEventListener('click', function() {
          const tokenInput = document.getElementById('token-input');
          const token = tokenInput.value;

          if (!token) {
              alert('请输入Token');
              return;
          }

          fetch('http://tacticus-api.haogame.top/api/v1/player', {
              headers: {
                  'X-API-KEY': token,
                  'Content-Type': 'application/json'
              },
              method: 'GET'
          })
          .then(response => {
              if (!response.ok) {
                  throw new Error('API 请求失败: ' + response.statusText);
              }
              return response.json();
          })
          .then(data => {
              lastData = data;
              renderData();
              showInventory();
          })
          .catch(error => {
              console.error('Error loading hero data from API:', error);
          });
      });
  }
});
