
function normalizeText(text) {
	let dict = {};
	for (let t of text['mSource']['mTerms']) {
		let name = t['Term'];
		let n = "";
		if (name.indexOf("Abilities") == 0) {
			n = name.substring(10);
		} else if (name.indexOf("Units/") == 0) {
			n = name.substring(6);
		} else if (name.indexOf("UnitDetails/") == 0) {
			n = name.substring(12);
		} else if (name.indexOf("Quests/") == 0) {
			n = name.substring(7);
		} else if (name.indexOf("Traits/") == 0) {
			n = name;
		} else if (name.indexOf("Upgrades/") == 0) {
			n = name.substring(9);
		} else if (name.indexOf("S/Ability") == 0) {
			n = name;
		}
		if (n != "") {
			if (!(n in dict)) {
				dict[n] = [];
			}
			dict[n] = dict[n].concat(t['Languages']);
		}
	}

	for (let n in dict) {
		let arr = dict[n];
		for (let i in arr) {
			arr[i] = arr[i].replace(/<\/style>/g, "</span>").replace(/<style/g, "<span class");
			arr[i] = arr[i].replace(/<\/color>/g, "</span>").replace(/<color=/g, "<span class=color:");
			arr[i] = arr[i].replace(/<\/link>/g, "</span>").replace(/<link/g, "<span class");
		}
	}
	return dict;
}

function trans(key, map) {
	if (key in map) {
		return map[key];
	}
	return key;
}

function toPercent(value) {
	return Number(value * 100).toFixed(0) + '%';
}