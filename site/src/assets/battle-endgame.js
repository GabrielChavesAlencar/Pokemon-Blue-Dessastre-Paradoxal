// Endgame presentation of sourced original-game battles. These are not MapID trainer IDs.
const postgameRegions=new Set(['HOENN','SINNOH','UNOVA','KALOS','ALOLA','GALAR','PALDEA','HISUI']);
export const hasRegionalEndgame=region=>postgameRegions.has(region);
const full='2º time · Full Power';
const alt='Full Power';
const gyms=new Set(['Allister','Bea','Gordie','Kabu','Melony','Milo','Nessa','Piers','Raihan','Bede','Opal']);
const originalCup=new Set(['Leon','Allister','Bea','Bede','Hop','Marnie','Nessa','Raihan']);
const hisuiNobles=new Set(['Arcanine','Avalugg','Electrode','Kleavor','Lilligant']);
const hisuiPractice=new Set(['Akari','Rei','Beni','Ingo','Kamado','Ress','Bren','Wenton','Zisu','Adaman','Irida']);
const islandElite=new Set(['Acerola','Hala','Kahili','Molayne','Olivia']);
const platinumRematches=new Set(['Candice','Maylene','Volkner','Byron','Gardenia','Roark','Wake','Fantina','Aaron','Bertha','Flint','Lucian','Cynthia']);
const bw1Elite=new Set(['Shauntal','Marshal','Grimsley','Caitlin']);
const kalosChateau=new Set(['Viola','Korrina','Ramos','Clemont','Valerie','Olympia','Wulfric','Grant','Wikstrom','Malva','Drasna','Siebold','Diantha']);
const paldeaGyms=new Set(['Katy','Brassius','Iono','Kofu','Larry','Ryme','Tulip','Grusha']);
const paldeaLeague=new Set(['Rika','Poppy','Larry','Hassel','Geeta']);
const blueberryLeague=new Set(['Crispin','Amarys','Lacey','Drayton','Kieran']);
const tag=(kind,label,extra={})=>({kind,label,regionalEndgame:true,...extra});
const idOf=match=>Number(/^Registro (\d+)$/.exec(match??'')?.[1]);
const labelStarter=note=>/Inicial do jogador: (\w+)\b/.exec(note??'')?.[1];
export const isGymCupName=name=>gyms.has(name);
export const regionalEndgameNote={
  HOENN:'As revanches de ginásio usam o último time de Emerald; as revanches da Liga usam Omega Ruby / Alpha Sapphire. Wallace, campeão de Emerald, não tem um segundo time na Liga desse jogo.',
  SINNOH:'O pós-jogo de Platinum separa o Battleground das revanches da Liga Pokémon.',
  UNOVA:'O PWT é um torneio de Black 2 / White 2: a lista mostra a reserva de espécies, não seis adversários fixos. Iris é líder em White e campeã nas continuações.',
  KALOS:'As revanches do Battle Château não são novas rodadas da Liga. Os níveis mostrados são os níveis-base do Château, sem os efeitos dos decretos.',
  ALOLA:'Alola tem Grandes Provas com kahunas, não ginásios. Só os membros da Elite Four têm revanches nessa função; a defesa do título é outra etapa.',
  GALAR:'Galar não tem Elite Four. A Copa dos Campeões é um torneio; as variantes reforçadas aparecem depois do Torneio das Estrelas, que é outro evento.',
  PALDEA:'Revanches de ginásio, Torneio da Academia de Mesagoza e convidados do Clube da Liga da Blueberry são confrontos diferentes. Rika, Poppy, Larry e Hassel não fazem uma segunda avaliação regular da Liga.',
  HISUI:'Hisui não tem ginásios, Liga ou Elite Four. Os confrontos extras aqui são treinos, revanches de Pokémon nobres ou desafios do pós-jogo.'
};
export function categorizeEndgame({region,name,role,area,variant,roleLabel,note,match,sourceGame,source,team}){
  if(!postgameRegions.has(region))return {};
  const num=idOf(match);
  const level=team[0]?.level;
  const record=(n,m)=>num>=n&&num<=m;
  const originalLink=(...hosts)=>hosts.includes(new URL(source).hostname);
  const pokefeu=()=>source.startsWith('https://github.com/JonatanUHC/PokeFeur/blob/');
  if(region==='SINNOH'&&sourceGame==='Pokémon Platinum'&&pokefeu()&&platinumRematches.has(name)&&variant==='Revanche'){
    if(role==='gym'&&area==='Survival Area · Battleground'&&record(853,860))return tag('rematch',full+' · Battleground');
    if(['elite','champion'].includes(role)&&record(866,870))return tag('rematch',full+' · Liga de Platinum');
  }
  if(region==='UNOVA'){
    if(sourceGame==='Pokémon Black / White'&&pokefeu()){
      if(role==='elite'&&bw1Elite.has(name)&&record(563,566)&&variant==='Revanche')return tag('rematch',full+' · Liga de Black / White');
      if(role==='champion'&&name==='Alder'&&num===407&&variant==='Pós-jogo')return tag('challenge',alt+' · Campeão do pós-jogo');
    }
    if(sourceGame==='Pokémon Black 2 / White 2'&&source.startsWith('https://github.com/fuddlesworth/pokebw2/blob/')){
      if(role==='gym'&&match?.startsWith('PWT-Leaders:')&&team.length===6&&level===50)
        return tag('tournament',alt+' · Torneio de Líderes de Unova',{pool:true});
      if((role==='elite'&&bw1Elite.has(name)||role==='champion'&&name==='Iris')&&area==='Liga Pokémon'&&match?.startsWith('B2W2-Liga:')&&variant==='Revanche da Liga')
        return tag('rematch',full+' · Liga de Black 2 / White 2');
    }
  }
  if(region==='KALOS'&&sourceGame==='Pokémon X / Y'&&pokefeu()&&kalosChateau.has(name)&&area==='Battle Chateau'&&variant==='Revanche do Battle Chateau'){
    if(((role==='gym'&&(record(254,268)||num===279))||(role==='elite'&&record(272,275))||(role==='champion'&&num===277))) {
      // Label levels, not inferred admission rules/ranks. Different sets of the same leader stay visible.
      return tag('rematch',full+' · Battle Château · Nv. '+level);
    }
  }
  if(region==='PALDEA'&&sourceGame==='Pokémon Scarlet / Violet'){
    if(pokefeu()&&role==='gym'&&paldeaGyms.has(name)&&[396,400,405,407,409,412,417,422].includes(num)&&variant==='Revanche pós-jogo')return tag('rematch',full+' · Reavaliação do ginásio');
    if(pokefeu()&&variant?.startsWith('Academy Ace Tournament')&&area==='Mesagoza · Academia'&&(paldeaLeague.has(name)||name==='Nemona'))
      return tag('tournament',alt+' · Torneio da Academia'+(name==='Nemona'?' · '+variant.split(' · ').at(-1):''));
    if(pokefeu()&&variant==='Convidado · DLC The Indigo Disk'&&area==='Blueberry Academy · Clube da Liga'&&(paldeaGyms.has(name)||paldeaLeague.has(name)||blueberryLeague.has(name)))
      return tag('challenge',alt+' · Convidado no Clube da Liga');
    if(blueberryLeague.has(name)&&area==='Blueberry Academy · Clube da Liga'&&variant==='Revanche de Blueberry'&&source.endsWith('/leagueclubbattles.shtml'))
      return tag('rematch',full+' · Blueberry',{roleLabel:role==='champion'?'Campeão de Blueberry':'Elite Four de Blueberry'});
    if(blueberryLeague.has(name)&&variant==='Liga de Blueberry'&&source.endsWith('/blueberryelitefour.shtml'))
      return {roleLabel:role==='champion'?'Campeão de Blueberry':'Elite Four de Blueberry'};
  }
  if(region==='ALOLA'){
    const editions=['Pokémon Sun / Moon','Pokémon Ultra Sun / Ultra Moon'];
    if(!editions.includes(sourceGame))return {};
    if(role==='elite'&&area==='Mount Lanakila'&&originalLink('www.serebii.net')){
      if(roleLabel==='Desafiante ao título'&&note?.startsWith('Defesa do título no pós-jogo'))
        return tag('title-defense',alt+' · Defesa do título'+(labelStarter(note)?' · inicial '+labelStarter(note):''),{role:'title-defense',roleLabel:'Desafiante ao título'});
      if(islandElite.has(name)&&note==='Revanche da Elite Four após concluir a Liga.')
        return tag('rematch',full+' · Elite Four');
    }
    if(role==='champion'&&roleLabel==='Desafiante final da Liga'&&area==='Mount Lanakila')return {role:'title-finalist',roleLabel:'Desafiante final da Liga'};
    if((role==='gym'||role==='story')&&roleLabel?.startsWith('Kahuna')){
      if(variant==='Revanche do kahuna')return tag('rematch',full+' · Revanche do kahuna',{role:'kahuna',roleLabel:'Kahuna'});
      if(variant==='Luta em outra prova')return {role:'kahuna',roleLabel:'Kahuna · luta de história'};
      return {role:'kahuna'};
    }
  }
  if(region==='GALAR'&&area==='Wyndon Stadium'&&originalLink('www.serebii.net')){
    if(role==='story'&&variant==='Galarian Star Tournament · duplas'&&source.endsWith('/galarianstartournament.shtml'))
      return tag('tournament',alt+' · Torneio das Estrelas (duplas)',{role:'star-cup',roleLabel:'Participante do Torneio das Estrelas'});
    if(role==='elite'&&(roleLabel==='Copa dos Campeões'||roleLabel==='Revanche da Copa dos Campeões')){
      const display=name==='Leon'?{role:'champion',roleLabel:'Campeão original · Copa dos Campeões'}:{role:'cup',roleLabel:'Participante da Copa dos Campeões'};
      if(roleLabel==='Revanche da Copa dos Campeões'&&note?.startsWith('Revanche da Copa dos Campeões no pós-jogo')){
        const stronger=note.includes('Time após o Torneio das Estrelas de Galar');
        const entry=labelStarter(note), form=/Variante (Flapple|Appletun)/.exec(note??'')?.[1];
        const isRepeat=originalCup.has(name);
        return tag(isRepeat?'rematch':'tournament',
          (stronger?alt+' · Copa reforçada':(isRepeat?full:alt)+' · Copa dos Campeões')
          +(entry?' · inicial '+entry:'')+(form?' · '+form:''),display);
      }
      return display;
    }
  }
  if(region==='HISUI'&&sourceGame==='Pokémon Legends: Arceus'){
    if(role==='story'&&area==='Training Grounds'&&variant?.startsWith('Path of Tenacity · ')&&source.endsWith('/pathoftenacity.shtml'))
      return tag('challenge',alt+' · Caminho da Tenacidade · '+variant.split(' · ').at(-1),name==='Zisu'?{role:'postgame',roleLabel:'Treinadora do pós-jogo'}:{});
    if(role==='story'&&hisuiNobles.has(name)&&roleLabel==='Revanche de nobre'&&note?.startsWith('Revanche do Pokémon nobre')&&level===70)
      return tag('rematch',full+' · Revanche de Pokémon nobre');
    if(area==='Training Grounds'&&hisuiPractice.has(name)&&originalLink('www.serebii.net')&&source.endsWith('/ingobattles.shtml')){
      const isTrainer=role==='trainer';
      const extra=variant?.startsWith('Desafio')?' · '+variant.split(' · ').at(-1):'';
      return tag('challenge',alt+' · Treino do pós-jogo'+extra,isTrainer?{role:'postgame',roleLabel:'Treinador do pós-jogo'}:{});
    }
    if(role==='story'&&variant==='Revanche lendária'&&['Dialga','Palkia','Arceus'].includes(name)&&source.endsWith('/arceus.shtml'))
      return tag('rematch',full+' · Revanche lendária');
    if(role==='story'&&area==='Temple of Sinnoh'&&(name==='Volo'&&note?.includes('pós-jogo')||name==='Giratina'&&note?.includes('fase após a batalha de Volo')))
      return tag('challenge',alt+' · Confronto do pós-jogo'+(name==='Giratina'? ' · '+note.split(' após')[0] : ''));
  }
  if(region==='HOENN'){
    if(sourceGame==='Pokémon Emerald'&&source.startsWith('https://github.com/pret/pokeemerald/blob/')&&role==='gym'&&variant==='Última revanche do ginásio')
      return tag('rematch',alt+' · Última revanche em Emerald');
    if(sourceGame==='Pokémon Omega Ruby / Alpha Sapphire'&&['elite','champion'].includes(role)&&variant==='Revanche após o Episódio Delta')
      return tag('rematch',full+' · Liga após o Episódio Delta');
  }
  return {};
}
