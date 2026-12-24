module PaldeaLeagueRosters
  def self.roster(text)
    text.strip.split("\n").map do |row|
      species,level,ability,moves,tera=row.strip.split
      [species.to_sym,Integer(level),ability.to_sym,moves.split(",").map(&:to_sym).freeze,nil,
        tera && tera.to_sym].freeze
    end.freeze
  end
  TEAMS={
    rika:roster(<<~TEAM),
      WHISCASH 57 OBLIVIOUS MUDDYWATER,EARTHPOWER,BLIZZARD,FUTURESIGHT
      CAMERUPT 57 MAGMAARMOR EARTHPOWER,FIREBLAST,FLASHCANNON,YAWN
      DONPHAN 57 STURDY EARTHQUAKE,STONEEDGE,IRONHEAD,POISONJAB
      DUGTRIO 57 SANDVEIL EARTHQUAKE,ROCKSLIDE,SUCKERPUNCH,SANDSTORM
      CLODSIRE 58 WATERABSORB EARTHQUAKE,LIQUIDATION,TOXIC,PROTECT GROUND
    TEAM
    poppy:roster(<<~TEAM),
      COPPERAJAH 58 SHEERFORCE HIGHHORSEPOWER,PLAYROUGH,HEAVYSLAM,STEALTHROCK
      MAGNEZONE 58 STURDY DISCHARGE,FLASHCANNON,LIGHTSCREEN,TRIATTACK
      BRONZONG 58 LEVITATE IRONHEAD,ZENHEADBUTT,ROCKBLAST,EARTHQUAKE
      CORVIKNIGHT 58 PRESSURE BRAVEBIRD,IRONHEAD,BODYPRESS,IRONDEFENSE
      TINKATON 59 MOLDBREAKER PLAYROUGH,GIGATONHAMMER,BRICKBREAK,STONEEDGE STEEL
    TEAM
    larry:roster(<<~TEAM),
      TROPIUS 59 CHLOROPHYLL AIRSLASH,SOLARBEAM,DRAGONPULSE,SUNNYDAY
      ORICORIO 59 DANCER REVELATIONDANCE,AIRSLASH,TEETERDANCE,ICYWIND
      ALTARIA 59 NATURALCURE MOONBLAST,FLAMETHROWER,ICEBEAM,DRAGONPULSE
      STARAPTOR 59 INTIMIDATE FACADE,BRAVEBIRD,CLOSECOMBAT,THIEF
      FLAMIGO 60 SCRAPPY BRAVEBIRD,CLOSECOMBAT,THROATCHOP,LIQUIDATION FLYING
    TEAM
    hassel:roster(<<~TEAM),
      NOIVERN 60 INFILTRATOR AIRSLASH,DRAGONPULSE,SUPERFANG,HYPERVOICE
      HAXORUS 60 MOLDBREAKER DRAGONCLAW,CRUNCH,IRONHEAD,ROCKTOMB
      DRAGALGE 60 POISONPOINT SLUDGEBOMB,DRAGONPULSE,HYDROPUMP,THUNDERBOLT
      FLAPPLE 60 RIPEN DRAGONRUSH,SEEDBOMB,AERIALACE,LEECHSEED
      BAXCALIBUR 61 THERMALEXCHANGE ICICLECRASH,BRICKBREAK,GLAIVERUSH DRAGON
    TEAM
    geeta:roster(<<~TEAM),
      ESPATHRA 61 OPPORTUNIST LUMINACRASH,DAZZLINGGLEAM,QUICKATTACK,REFLECT
      GOGOAT 61 SAPSIPPER HORNLEECH,ZENHEADBUTT,PLAYROUGH,BULKUP
      VELUZA 61 MOLDBREAKER AQUAJET,LIQUIDATION,PSYCHOCUT,ICEFANG
      AVALUGG 61 OWNTEMPO AVALANCHE,CRUNCH,EARTHQUAKE,BODYPRESS
      KINGAMBIT 61 SUPREMEOVERLORD IRONHEAD,KOWTOWCLEAVE,ZENHEADBUTT,STONEEDGE
      GLIMMORA 62 TOXICDEBRIS TERABLAST,SLUDGEWAVE,EARTHPOWER,DAZZLINGGLEAM ROCK
    TEAM
    nemona:roster(<<~TEAM),
      LYCANROC 65 SANDRUSH ACCELEROCK,DRILLRUN,STONEEDGE,STEALTHROCK
      GOODRA 65 SAPSIPPER DRAGONPULSE,MUDDYWATER,ICEBEAM,SLUDGEBOMB
      DUDUNSPARCE 65 SERENEGRACE HYPERDRILL,DRILLRUN,DRAGONRUSH,COIL
      ORTHWORM 65 EARTHEATER IRONTAIL,BODYPRESS,EARTHQUAKE,ROCKBLAST
      PAWMOT 65 VOLTABSORB DOUBLESHOCK,CLOSECOMBAT,ICEPUNCH,QUICKATTACK
    TEAM
  }.freeze
  ACE={
    "SPRIGATITO"=>roster("QUAQUAVAL 66 TORRENT AQUASTEP,BRICKBREAK,AERIALACE,ICESPINNER WATER").first,
    "FUECOCO"=>roster("MEOWSCARADA 66 OVERGROW FLOWERTRICK,NIGHTSLASH,PLAYROUGH,SHADOWCLAW GRASS").first,
    "QUAXLY"=>roster("SKELEDIRGE 66 BLAZE TORCHSONG,EARTHPOWER,SHADOWBALL,SNARL FIRE").first,
  }.freeze

  def self.team(role,starter)
    core=TEAMS[role]
    return core unless role==:nemona
    ace=ACE[starter]
    ace ? (core+[ace]).freeze : nil
  end

  TYPES={geeta:{0=>[:PSYCHIC].freeze}.freeze,nemona:{2=>[:NORMAL].freeze}.freeze}.freeze
  FORMS={larry:{1=>1}.freeze}.freeze
end

# Paldea's Champion Assessment and the end of Victory Road.
# Interviews and pacing cross-checked against https://www.youtube.com/watch?v=wQ2nMkS75wo .
module PaldeaVictoryRoad
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  B=PaldeaGymBattleKit
  R=PaldeaLeagueRosters
  LEAGUE=8033
  CITY=8002
  KEY="paldea.story.victory.assessment.v1"
  FINAL="paldea.story.victory.nemona_final.v1"
  LEAGUE_CLEAR="paldea.story.victory.geeta_clear.v1"
  ORDER=[:rika,:poppy,:larry,:hassel,:geeta,:nemona].freeze
  PEOPLE={
    rika:["Rika",12296,1],poppy:["Poppy",12508,1],larry:["Larry",12720,0],
    hassel:["Hassel",12932,0],geeta:["Geeta",14880,1],nemona:["Nemona",15840,1],
  }.transform_values(&:freeze).freeze
  GYMS={
    cortondo:["Cortondo","Katy","Inseto",PaldeaCortondoKaty],
    artazon:["Artazon","Brassius","Planta",PaldeaArtazonBrassius],
    cascarrafa:["Cascarrafa","Kofu","Água",PaldeaCascarrafaKofu],
    levincia:["Levincia","Iono","Elétrico",PaldeaLevinciaIono],
    medali:["Medali","Larry","Normal",PaldeaMedali],
    montenevera:["Montenevera","Ryme","Fantasma",PaldeaMontenevera],
    alfornada:["Alfornada","Tulip","Psíquico",PaldeaAlfornada],
    glaseado:["Glaseado","Grusha","Gelo",PaldeaGlaseado],
  }.transform_values(&:freeze).freeze
  LABELS={
    city_road:"Mesagoza trail to the Pokemon League",welcome:"Return to Mesagoza from the League",
    desk_entry:"Pokemon League front door",desk_exit:"Exit Rika interview room",
    interview:"Rika asks the Champion Assessment",elite_entry:"Door to the Elite Test",
    elite_exit:"Return to the interview hall",terrace_entry:"Door to the Champion terrace",
    terrace_exit:"Return from the Champion terrace",rika:"Elite Four Rika",poppy:"Elite Four Poppy",
    larry:"Elite Four Larry",hassel:"Elite Four Hassel",geeta:"Top Champion Geeta",
    nemona:"Nemona in Mesagoza final match",
  }.freeze
  CATEGORY={"SPRIGATITO"=>"Gato de Planta","FUECOCO"=>"Crocodilo de Fogo","QUAXLY"=>"Patinho"}.freeze
  TRANSPORT={"a pé"=>:walk,"montado"=>:ride,"táxi aéreo"=>:fly}.freeze
  PLAN={"Ficar mais forte"=>:stronger,"Batalhar com Nemona"=>:nemona,"Encontrar meu tesouro"=>:treasure}.freeze

  def self.badges(world)
    return [] unless H.briefed?(world)
    GYMS.select { |_key,details| details[3].badge?(world) }.keys
  end

  def self.stage(world)
    n=A.current_state(world).fetch(KEY,0)
    raise ArgumentError,"Invalid Victory Road state" unless n.is_a?(Integer) && n.between?(0,7)
    n
  end

  def self.complete?(world)
    H.briefed?(world) && stage(world)==7 && A.current_state(world)[FINAL]==true
  end

  def self.payout_key(role)
    "paldea.story.victory.payout.#{role}.v1"
  end

  # League-clear is Geeta's genuine win, before returning to fight Nemona.
  # Pre-receipt saves are recognised only when the existing owned sequence
  # committed all five exact payout facts and advanced past Geeta.
  # This projection never modifies saves or advances a story.
  def self.league_clear_receipt(world)
    return nil unless H.briefed?(world) && stage(world)>=6 && badges(world).length==GYMS.length
    facts=A.current_state(world)
    return nil unless ORDER.first(5).all? { |role| facts[payout_key(role)]==true }
    return nil if facts.key?(LEAGUE_CLEAR) && facts[LEAGUE_CLEAR]!=true
    {version: 1, opponent: :geeta,
     proof: facts[LEAGUE_CLEAR]==true ? :owned_win : :verified_legacy_wins}.freeze
  end

  def self.league_cleared?(world)
    !league_clear_receipt(world).nil?
  end

  def self.starter(world)
    core=PaldeaOpeningStarter
    core::Fact.fact_species(core.current_state(world))
  end

  def self.edition(world)
    PaldeaOpeningAcademy.edition(world)
  end

  def self.owner?(map,event,id,role)
    return false unless map && LABELS.key?(role)
    expected=[:city_road,:nemona].include?(role) ? CITY : LEAGUE
    map.map_id==expected && F.owner?(map,event,id,"Paldea: #{LABELS.fetch(role)} [QA]")
  end

  def self.interview_answers?(answers,school,partner)
    return false unless answers.is_a?(Array) && answers.length==10 &&
      ["Naranja","Uva"].include?(school) && CATEGORY.key?(partner)
    transit,academy,visit,reason,gym,leader,type,category,repeat,positive=answers
    row=GYMS[gym]
    row && TRANSPORT.value?(transit) && academy==school && visit==:champion && PLAN.value?(reason) &&
      leader==row[1] && type==row[2] && category==CATEGORY.fetch(partner) && repeat==reason && positive==true
  end

  def self.assess(world:,map:,event:,id:,school:,starter:,choose:)
    return :wrong_owner unless owner?(map,event,id,:interview)
    return :badges_required unless badges(world).length==GYMS.length
    return :already_passed if stage(world)>0
    before=A.current_state(world)
    answer=choose.call
    return :did_not_pass unless interview_answers?(answer,school,starter) &&
      A.current_state(world)==before && badges(world).length==GYMS.length
    world.instance_variable_set(A::STORE,before.merge(KEY=>1).freeze)
    :passed
  end

  def self.challenge(world:,map:,event:,id:,role:,player:,starter:,battle:,heal:)
    return :wrong_owner unless owner?(map,event,id,role) && ORDER.include?(role)
    return :badges_required unless badges(world).length==GYMS.length
    n=stage(world)
    return :already_complete if n==7
    return :out_of_order unless ORDER[n-1]==role && n>0
    return :busy if @active
    team=R.team(role,starter)
    return :starter_required if team.nil?
    @active=true
    begin
      rows=A.current_state(world)
      name,cash,g=PEOPLE.fetch(role)
      result=battle.call(role,name,team,g)
      return :unfinished unless A.current_state(world)==rows
      if result==2
        # Losing the Elite/Champion test returns to its first opponent, not to a
        # fake completion. Defeat against Nemona can simply be retried.
        world.instance_variable_set(A::STORE,rows.merge(KEY=>1).freeze) if role!=:nemona
        heal.call
        return :defeat
      end
      return :unfinished unless result==1
      money=player.money
      payout=payout_key(role)
      begin
        player.money=money+cash unless rows[payout]
        new_rows=rows.merge(KEY=>n+1,payout=>true)
        new_rows[LEAGUE_CLEAR]=true if role==:geeta
        new_rows[FINAL]=true if role==:nemona
        world.instance_variable_set(A::STORE,new_rows.freeze)
      rescue StandardError
        player.money=money
        return :payout_failed
      end
      # Cool down between Geeta and the rival finale. The player decides
      # whether to use items between Elite encounters; don't heal those teams.
      heal.call if role==:geeta
      :won
    ensure
      @active=false
    end
  end

  def self.pick(prompt,options)
    keys=options.keys
    i=pbMessage(prompt,options.values+["Sair"],options.length+1)
    i && i>=0 && i<keys.length ? keys[i] : nil
  end

  def self.ask
    a=[]
    a<<pick("Rika: Como você veio até a Liga?",TRANSPORT.invert)
    a<<pick("Qual é a sua Academia?",{"Naranja"=>"Naranja","Uva"=>"Uva","Manzana"=>"Manzana"})
    a<<pick("Por que veio à Liga?",{champion:"Quero ser Campeão",capture:"Vim capturar Pokémon",fun:"Só para passear"})
    a<<pick("O que pretende fazer quando for Campeão?",PLAN.invert)
    a<<pick("Qual ginásio deu mais trabalho?",GYMS.transform_values(&:first))
    a<<pick("Quem era o Líder desse ginásio?",GYMS.values.map { |row| [row[1],row[1]] }.to_h)
    a<<pick("Qual era o tipo desse Líder?",GYMS.values.map { |row| [row[2],row[2]] }.to_h)
    a<<pick("Qual a categoria do seu primeiro parceiro?",CATEGORY.values.to_h { |label| [label,label] })
    a<<pick("Repita: o que pretende fazer quando for Campeão?",PLAN.invert)
    a<<pick("Você gosta de Pokémon?",{true=>"Sim",false=>"Não"})
    a
  end

  def self.native(role,name,team,gender)
    type="PALDEA_QA_LEAGUE_#{role.to_s.upcase}".to_sym
    title=[:geeta,:nemona].include?(role) ? "Campeão" : "Elite Quatro"
    return nil unless B.register(type,type.to_s,title,gender)
    B.battle(type,name,team,types:R::TYPES.fetch(role,{}),forms:R::FORMS.fetch(role,{}))
  end

  def self.at?(id,event,key,x,y)
    owner?($game_map,event,id,key) && [$game_player.x,$game_player.y]==[x,y] &&
      PaldeaLevinciaStream.adjacent?($game_player,event)
  end

  def self.gate?(id,event,key,x,y)
    return false unless at?(id,event,key,x,y) && H.briefed?($PokemonGlobal)
    n=stage($PokemonGlobal)
    case key
    when :city_road,:welcome,:desk_exit,:elite_exit,:terrace_exit then true
    when :desk_entry
      accepted=badges($PokemonGlobal).length==GYMS.length
      pbMessage("A avaliação exige as oito insígnias de Paldea.") unless accepted
      accepted
    when :elite_entry then n>=1
    when :terrace_entry then n>=5
    else false
    end
  end

  def self.action(id,event,key,x,y)
    return unless at?(id,event,key,x,y)
    world=$PokemonGlobal
    if key==:interview
      reply=assess(world:world,map:$game_map,event:event,id:id,school:edition(world),
          starter:starter(world),choose:method(:ask))
      case reply
      when :passed then pbMessage("Rika: A entrevista terminou. Passe pela porta e comece a prova prática.")
      when :did_not_pass then pbMessage("Rika: As respostas não conferem. Você pode tentar novamente.")
      when :badges_required then pbMessage("Rika: Traga suas oito insígnias.")
      end
      return reply
    end
    reply=challenge(world:world,map:$game_map,event:event,id:id,role:key,player:$player,starter:starter(world),
      battle:method(:native),heal:-> { $player.heal_party })
    case reply
    when :defeat
      pbMessage(key==:nemona ? "Nemona: Quando estiver pronto, vamos de novo." : "A prova prática volta a começar com Rika.")
    when :won
      pbMessage("Geeta: Você é Campeão! Nemona espera por você na praça de Mesagoza.") if key==:geeta
      pbMessage("Nemona: Finalmente! Uma batalha entre iguais. A Rota da Vitória está concluída.") if key==:nemona
    when :out_of_order
      pbMessage("Conclua primeiro a etapa anterior da avaliação.")
    end
    reply
  end
end

# Stable read-only interface for post-League integrations. The Victory Road
# state remains owned by the existing module and isn't duplicated here.
module PaldeaLeagueVictory
  def self.league_clear?(world)
    PaldeaVictoryRoad.league_cleared?(world)
  end
end
