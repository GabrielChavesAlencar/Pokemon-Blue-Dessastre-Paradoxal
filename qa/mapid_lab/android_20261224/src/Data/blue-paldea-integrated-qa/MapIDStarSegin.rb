# frozen_string_literal: true
# Battle data for actual engine challenges. Loading does not register/change
# any shared species data, trainer data, save variables or Pokémon.
module PaldeaStarfallBattles
  TRAINERS = {segin:"Giacomo",schedar:"Mela",navi:"Atticus",ruchbah:"Ortega",caph:"Eri",
              clavell:"Clavell",penny:"Penny",guard_navi:"Youssef",guard_ruchbah:"Harrington",
              guard_caph:"Carmen"}.freeze

  def self.mon(species,level,ability=nil,moves=[],tera=nil,form=0,type=nil)
    [species,level,ability,moves.freeze,tera,form,type].freeze
  end

  BASES = {
    segin: [
      mon(:PAWNIARD,21,:DEFIANT,%i[METALCLAW FURYCUTTER AERIALACE SNARL]),
      mon(:REVAVROOM,20,:INTIMIDATE,%i[WICKEDTORQUE SWIFT METALSOUND SPINOUT],nil,5,:DARK)
    ].freeze,
    schedar: [
      mon(:TORKOAL,27,:DROUGHT,%i[FLAMEWHEEL CLEARSMOG]),
      mon(:REVAVROOM,26,:SPEEDBOOST,%i[BLAZINGTORQUE SWIFT OVERHEAT SCREECH],nil,1,:FIRE)
    ].freeze,
    navi: [
      mon(:SKUNTANK,32,:STENCH,%i[SUCKERPUNCH TOXIC VENOSHOCK]),
      mon(:MUK,32,:STENCH,%i[SLUDGEWAVE MUDSLAP]),
      mon(:REVAVROOM,33,:OVERCOAT,%i[IRONHEAD SLUDGE ASSURANCE BULLDOZE]),
      mon(:REVAVROOM,32,:TOXICDEBRIS,%i[NOXIOUSTORQUE SPINOUT SMOG FLAMECHARGE],nil,4,:POISON)
    ].freeze,
    ruchbah: [
      mon(:AZUMARILL,50,:HUGEPOWER,%i[AQUATAIL PLAYROUGH BOUNCE CHARM]),
      mon(:WIGGLYTUFF,50,:CUTECHARM,%i[BODYSLAM PLAYROUGH GYROBALL CHARM]),
      mon(:DACHSBUN,51,:WELLBAKEDBODY,%i[CRUNCH PLAYROUGH BABYDOLLEYES MUDSLAP]),
      mon(:REVAVROOM,50,:MISTYSURGE,%i[MAGICALTORQUE SPINOUT STEELROLLER CONFUSERAY],nil,2,:FAIRY)
    ].freeze,
    caph: [
      mon(:TOXICROAK,55,:ANTICIPATION,%i[POISONJAB BRICKBREAK SUCKERPUNCH]),
      mon(:PASSIMIAN,55,:RECEIVER,%i[CLOSECOMBAT ROCKTOMB SEEDBOMB]),
      mon(:LUCARIO,55,:STEADFAST,%i[DRAGONPULSE AURASPHERE DARKPULSE]),
      mon(:ANNIHILAPE,56,:VITALSPIRIT,%i[RAGEFIST CLOSECOMBAT ICEPUNCH FIREPUNCH]),
      mon(:REVAVROOM,56,:STAMINA,%i[COMBATTORQUE SPINOUT HIGHHORSEPOWER SHIFTGEAR],nil,3,:FIGHTING)
    ].freeze
  }.freeze

  # A scoped 2D encounter distribution for the five-wave manual adaptation.
  POOLS = {
    segin:[18,%i[MURKROW SANDILE ZORUA STUNKY PAWNIARD SABLEYE]],
    schedar:[23,%i[TORKOAL NUMEL FLETCHINDER HOUNDOUR LITLEO CHARCADET]],
    navi:[28,%i[CROAGUNK GRIMER FOONGUS SHROODLE SKRELP VAROOM]],
    ruchbah:[46,%i[MARILL RALTS KLEFKI FIDOUGH MIMIKYU TINKATINK]],
    caph:[50,%i[MAKUHITA MEDITITE MANKEY RIOLU PASSIMIAN FLAMIGO]]
  }.transform_values { |lv,roster| [lv,roster.freeze].freeze }.freeze

  GUARDS = {
    segin:[mon(:MURKROW,19)].freeze,
    schedar:[mon(:HOUNDOUR,25)].freeze,
    navi:[mon(:GULPIN,30),mon(:SHROODLE,31)].freeze,
    ruchbah:[mon(:MORGREM,48),mon(:HATTREM,49)].freeze,
    caph:[mon(:CROAGUNK,54),mon(:PRIMEAPE,55)].freeze
  }.freeze

  COMMON = [
    mon(:ORANGURU,60,:INNERFOCUS,%i[YAWN DREAMEATER REFLECT FOULPLAY]),
    mon(:ABOMASNOW,60,:SNOWWARNING,%i[AURORAVEIL BLIZZARD WOODHAMMER ICESHARD]),
    mon(:POLTEAGEIST,60,:WEAKARMOR,%i[SHELLSMASH SHADOWBALL SUCKERPUNCH WILLOWISP])
  ].freeze
  HOUNDOOM = mon(:HOUNDOOM,60,:FLASHFIRE,%i[DARKPULSE FIREBLAST SLUDGEBOMB THUNDERFANG])
  AMOONGUSS = mon(:AMOONGUSS,60,:EFFECTSPORE,%i[SPORE TOXIC GIGADRAIN HEX])
  GYARADOS = mon(:GYARADOS,60,:INTIMIDATE,%i[AQUATAIL CRUNCH STONEEDGE EARTHQUAKE])
  CLAVELL = {
    SPRIGATITO: (COMMON+[AMOONGUSS,GYARADOS,mon(:SKELEDIRGE,61,:BLAZE,%i[SHADOWBALL TORCHSONG EARTHPOWER SNARL],:FIRE)]).freeze,
    QUAXLY: (COMMON+[GYARADOS,HOUNDOOM,mon(:MEOWSCARADA,61,:OVERGROW,%i[SHADOWCLAW FLOWERTRICK THUNDERPUNCH PLAYROUGH],:GRASS)]).freeze,
    FUECOCO: (COMMON+[HOUNDOOM,AMOONGUSS,mon(:QUAQUAVAL,61,:TORRENT,%i[BRICKBREAK AQUASTEP AERIALACE ICESPINNER],:WATER)]).freeze
  }.freeze
  PENNY = [
    mon(:UMBREON,62,:SYNCHRONIZE,%i[DARKPULSE QUICKATTACK BABYDOLLEYES PSYCHIC]),
    mon(:VAPOREON,62,:WATERABSORB,%i[HYDROPUMP QUICKATTACK BABYDOLLEYES AURORABEAM]),
    mon(:JOLTEON,62,:QUICKFEET,%i[THUNDER QUICKATTACK BABYDOLLEYES PINMISSILE]),
    mon(:FLAREON,62,:FLASHFIRE,%i[FLAREBLITZ QUICKATTACK BABYDOLLEYES FIRESPIN]),
    mon(:LEAFEON,62,:LEAFGUARD,%i[LEAFBLADE QUICKATTACK BABYDOLLEYES XSCISSOR]),
    mon(:SYLVEON,63,:CUTECHARM,%i[MOONBLAST QUICKATTACK BABYDOLLEYES SHADOWBALL],:FAIRY)
  ].freeze

  def self.for(role,crew,starter)
    case role
    when :guard then GUARDS[crew] && [[:"guard_#{crew}",GUARDS.fetch(crew)]]
    when :boss then BASES[crew] && [[crew,BASES.fetch(crew)]]
    when :bell
      return nil unless POOLS[crew]
      level,roster=POOLS.fetch(crew)
      Array.new(5) { |i| [:wave,roster.rotate(i).map { |m| mon(m,level) }.freeze] }
    when :clavell then CLAVELL[starter] && [[:clavell,CLAVELL.fetch(starter)]]
    when :penny then [[:penny,PENNY]]
    end
  end

  def self.active_type(pokemon)
    row=@owned && @owned.find { |pk,_,_| pk.equal?(pokemon) }
    row && row[1]
  end

  def self.active_tera(pokemon)
    row=@owned && @owned.find { |pk,_,_| pk.equal?(pokemon) }
    row && row[2]
  end

  module Types
    def types(*args)
      type=PaldeaStarfallBattles.active_type(self)
      type ? [type] : super(*args)
    end
  end

  module Tera
    def pbRegisterEnemySpecialAction(index)
      result=super
      return result unless index.odd? && PaldeaStarfallBattles.native_active?
      actor=@battle.battlers[index]
      tera=actor && PaldeaStarfallBattles.active_tera(actor.pokemon)
      if tera && actor.tera_type==tera
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
  end

  def self.native_active?
    !@owned.nil?
  end

  def self.native(tag,team)
    return nil if native_active? || BattleCreationHelperMethods.skip_battle?
    return nil unless $player && $player.party.any?(&:able?) && team.is_a?(Array) && team.length.between?(1,6)
    tera=team.any? { |r| r[4] }
    return nil if tera && (!GameData::Item.exists?(:TERAORB) || !Battle.method_defined?(:pbCanTerastallize?) ||
                            !Battle::AI.method_defined?(:pbRegisterEnemySpecialAction))
    spec=team.map do |species,level,ability,moves,t,form,type|
      return nil unless GameData::Species.exists?(species) && (!ability || GameData::Ability.exists?(ability)) &&
                        moves.all? { |m| GameData::Move.exists?(m) } &&
                        [t,type].compact.all? { |x| GameData::Type.exists?(x) }
      data=GameData::Species.get_species_form(species,form)
      return nil unless data && data.species==species && data.form==form
      row={species:species,level:level,form:form,no_tera:t.nil?}
      row[:ability]=ability if ability
      row[:moves]=moves.dup unless moves.empty?
      row[:tera_type]=t if t
      row
    end
    title=TRAINERS.fetch(tag,"Equipe Star")
    chiefs={segin: :MAPID_STAR_GIACOMO,schedar: :MAPID_STAR_MELA,navi: :MAPID_STAR_ATTICUS,ruchbah: :MAPID_STAR_ORTEGA,caph: :MAPID_STAR_ERI}.freeze
    final=PaldeaIdentidadesProgramadas::FINALE[tag]
    type=final ? PaldeaIdentidadesProgramadas.register(final) : chiefs.fetch(tag,:PALDEA_STARFALL_QA)
    return nil unless type && (!final || final[1]==title)
    expected_tag=if final
      PaldeaIdentidadesProgramadas::FLAG
    elsif tag==:segin
      "PaldeaAndroidSeginGiacomo"
    elsif chiefs.key?(tag)
      "PaldeaAndroidStar#{tag.to_s.capitalize}"
    else
      "PaldeaAndroidSeginGrunt"
    end
    data = GameData::TrainerType.try_get(type)
    if data
      return nil unless data.flags.include?(expected_tag)
    else
      GameData::TrainerType.register(id:type,real_name:"Equipe Star",gender:2,base_money:0,
                                     skill_level:100,flags:[expected_tag])
    end
    td=GameData::Trainer.new(id:[type,title,0],trainer_type:type,real_name:title,
      version:0,items:(tera ? [:TERAORB] : []),pokemon:spec)
    trainer=td.to_trainer
    return nil unless trainer.party.length==team.length
    team.zip(trainer.party).each do |(species,level,ability,_,_,form,_),foe|
      return nil unless foe.species==species && foe.level==level && foe.form==form
      foe.ability=ability if ability
      return nil if ability && foe.ability_id!=ability
    end
    Pokemon.prepend(Types) unless Pokemon.ancestors.include?(Types)
    Battle::AI.prepend(Tera) if tera && !Battle::AI.ancestors.include?(Tera)
    %w[single canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
    setBattleRule("outcomeVar",0)
    begin
      @owned=team.zip(trainer.party).map { |row,p| [p,row[6],row[4]].freeze }.freeze
      PaldeaKofuExactDuel.run($game_map.map_id,trainer) { TrainerBattle.start_core(trainer) }
    ensure
      @owned=nil
      $game_temp.clear_battle_rules
    end
  end
end

# frozen_string_literal: true
# Requires the approved Paldea prologue and Area Zero story contract.
# Owns only Starfall state inside the regional quest store, not global badges.
module PaldeaStarfall
  H = PaldeaTreasureHunt
  A = H::A
  F = H::F
  G = PaldeaAreaZeroStoryGate
  MAPS = {segin:8058,schedar:8059,navi:8060,ruchbah:8061,caph:8062}.freeze
  FRONTAGES = {segin:8018,schedar:8021,navi:8038,ruchbah:8026,caph:8025}.freeze
  CLAVELL = "paldea.starfall.clavell.won.v1"
  PENNY = "paldea.starfall.penny.battle_won.v1"
  OFFICE = "paldea.starfall.academy_office.v1"
  ENDING = G::ARCS.fetch(:starfall_street)
  REWARD = "paldea.starfall.tm169.v1"
  FINAL_ITEM = :TM169
  FINAL_MOVE = :DRACOMETEOR
  BASE_ITEMS = {
    segin: [:TM062,:FOULPLAY].freeze, schedar: [:TM038,:FLAMECHARGE].freeze,
    navi: [:TM102,:GUNKSHOT].freeze, ruchbah: [:TM079,:DAZZLINGGLEAM].freeze,
    caph: [:TM167,:CLOSECOMBAT].freeze
  }.freeze
  FINALE_MAP = {clavell:8002,penny:8002,office:8031,thanks:8002}.freeze

  def self.key(squad, phase)
    "paldea.starfall.#{squad}.#{phase}.v1"
  end

  # Immutable event bindings supplied by exact approved map mounting.
  # Construction alone never enables any marker or save mutation.
  def self.bind!(rows, append:false)
    raise ArgumentError,"Starfall event bindings already loaded" if @events && !append
    have=@events ? @events.dup : {}
    owners=have.values.to_h { |m,i,_,_| [[m,i],true] }
    tiles=have.values.to_h { |m,_,xy,_| [[m,*xy],true] }
    rows.each do |role,crew,m,i,xy,label|
      map=crew ? ([:guard,:camp_door].include?(role) ? FRONTAGES[crew] : MAPS[crew]) : FINALE_MAP[role]
      roles=crew ? [:guard,:bell,:boss,:camp_door,:camp_exit] : FINALE_MAP.keys
      unless map==m && roles.include?(role) && i.is_a?(Integer) && i>0 &&
             xy.is_a?(Array) && xy.length==2 && xy.all? { |n| n.is_a?(Integer) && n>=0 } &&
             label=="Paldea: Starfall #{[crew,role].compact.join(' ')} [QA]" &&
             !have.key?([role,crew]) && !owners.key?([m,i]) && !tiles.key?([m,*xy])
        raise ArgumentError,"Invalid or duplicate Starfall event owner"
      end
      have[[role,crew].freeze]=[m,i,xy.dup.freeze,label.dup.freeze].freeze
      owners[[m,i]]=true
      tiles[[m,*xy]]=true
    end
    @events=have.freeze
    Game_Event.prepend(ScopedPresence) if defined?(Game_Event) && !Game_Event.ancestors.include?(ScopedPresence)
  end

  def self.owned?(role,crew,map,event,id,player)
    row=@events && @events[[role,crew]]
    return false unless row && map && event && player && map.map_id==row[0] && id==row[1] &&
                        F.owner?(map,event,id,row[3]) && [event.x,event.y]==row[2]
    (player.x-event.x).abs+(player.y-event.y).abs==1
  end


  def self.bound_role(map_id,id,event)
    return nil unless @events
    pair=@events.find { |_,(m,i,xy,name)| m==map_id && i==id && name==event.name && [event.x,event.y]==xy }
    pair && pair[0]
  end

  def self.visible?(role,crew,global)
    return true if crew && role==:camp_exit
    return false unless global && H.briefed?(global)
    rows=A.current_state(global)
    if crew
      return rows[key(crew,:guard)]!=true if role==:guard
      return rows[key(crew,:guard)]==true if role==:camp_door
      return rows[key(crew,:guard)]==true && rows[key(crew,:barrage)]!=true if role==:bell
      return rows[key(crew,:barrage)]==true && rows[key(crew,:tm)]!=true if role==:boss
      return false
    end
    return false unless ready_for_finale?(global)
    case role
    when :clavell then rows[CLAVELL]!=true
    when :penny then rows[CLAVELL]==true && rows[PENNY]!=true
    when :office then rows[PENNY]==true && rows[OFFICE]!=true
    when :thanks then rows[OFFICE]==true && rows[REWARD]!=true
    else false
    end
  end

  module ScopedPresence
    def refresh
      output=super
      binding=PaldeaStarfall.bound_role(@map_id,@id,self)
      if binding
        if PaldeaStarfall.visible?(*binding,$PokemonGlobal)
          if @paldea_starfall_masked && @page
            @character_name=@page.graphic.character_name
          end
          @paldea_starfall_masked=false
        else
          @character_name=""
          @paldea_starfall_masked=true
        end
      end
      output
    end

    def start(*args)
      binding=PaldeaStarfall.bound_role(@map_id,@id,self)
      return if binding && !PaldeaStarfall.visible?(*binding,$PokemonGlobal)
      super(*args)
    end
  end

  def self.ready_for_finale?(global)
    H.briefed?(global) && MAPS.keys.all? do |crew|
      rows=A.current_state(global)
      rows[key(crew,:guard)]==true && rows[key(crew,:barrage)]==true && rows[key(crew,:boss)]==true
    end
  end

  # Used by the native conditional transfer event. Egress is always
  # recoverable, even on a staged save with no Paldea overview flag.
  def self.camp_transfer?(role,crew,global:,map:,event:,id:,player:)
    return false unless [:camp_door,:camp_exit].include?(role) && crew && MAPS.key?(crew)
    return false unless owned?(role,crew,map,event,id,player)
    role==:camp_exit || (H.briefed?(global) && A.current_state(global)[key(crew,:guard)]==true)
  end

  def self.on_camp_transfer?(id,event,role,crew)
    camp_transfer?(role,crew,global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$game_player)
  end

  # The 2D battle-engine adaptation runs five consecutive, owned trainer
  # waves of six opponents with a real monotonic ten-minute limit. Each wave
  # must be won; a loss, abort, expiration or inconsistent state records nothing.
  # There is deliberately no claim this is retail Let's Go auto-battle.
  def self.challenge(role,crew,global:,map:,event:,id:,player:,subject:,battle:,clock:,heal:,starter:)
    return :wrong_owner unless owned?(role,crew,map,event,id,player)
    return :briefing_required unless H.briefed?(global)
    return :not_battle_role unless (crew ? [:guard,:bell,:boss] : [:clavell,:penny]).include?(role)
    return :busy if @busy
    rows=A.current_state(global)
    marker=crew ? key(crew,role==:bell ? :barrage : role) : (role==:clavell ? CLAVELL : PENNY)
    return :already_won if rows[marker]==true
    if crew
      return :guard_required if role!=:guard && rows[key(crew,:guard)]!=true
      return :barrage_required if role==:boss && rows[key(crew,:barrage)]!=true
    else
      return :all_bases_required unless ready_for_finale?(global)
      return :clavell_required if role==:penny && rows[CLAVELL]!=true
    end
    decks=PaldeaStarfallBattles.for(role,crew,starter)
    return :unavailable unless decks && !decks.empty?
    return :unavailable if role==:bell && (decks.length!=5 || decks.any? { |_,party| party.length!=6 })
    @busy=true
    begin
      deadline=role==:bell ? clock.call+600 : nil
      decks.each do |tag,team|
        return :time_over if deadline && clock.call>=deadline
        verdict=battle.call(tag,team)
        return :state_changed unless $PokemonGlobal.equal?(global) && $game_map.equal?(map) &&
          $game_player.equal?(player) && !$game_temp.player_transferring &&
          owned?(role,crew,map,event,id,player) && A.current_state(global)==rows
        if verdict==2
          heal.call(subject)
          return :lost_retry
        end
        return :unfinished unless verdict==1
        return :time_over if deadline && clock.call>=deadline
      end
      global.instance_variable_set(A::STORE,rows.merge(marker=>true).freeze)
      :won
    ensure
      @busy=false
    end
  end

  def self.close_scene(role,global:,map:,event:,id:,player:,present:)
    return :wrong_owner unless [:office,:thanks].include?(role) && owned?(role,nil,map,event,id,player)
    return :all_bases_required unless ready_for_finale?(global)
    rows=A.current_state(global)
    return :penny_required unless rows[PENNY]==true && rows[CLAVELL]==true
    return :office_required if role==:thanks && rows[OFFICE]!=true
    marker=role==:office ? OFFICE : ENDING
    return :already_seen if rows[marker]==true
    return :busy if @busy
    @busy=true
    begin
      return :deferred unless present.call(role)==true && A.current_state(global)==rows
      global.instance_variable_set(A::STORE,rows.merge(marker=>true).freeze)
      :recorded
    ensure
      @busy=false
    end
  end

  # TM numbers belong to a generation; never grant a same-number machine
  # that teaches a different move in this installation. Prefer the original
  # number, then the installation's unique existing TM that teaches that move.
  def self.machine(data,number,move)
    matches=->(record) { record && record.field_use==3 && record.move==move }
    record=data.try_get(number)
    return record.id if matches.call(record)
    other=[]
    data.each { |entry| other << entry.id if matches.call(entry) }
    other.uniq!
    other.length==1 ? other[0] : nil
  end

  def self.reward(global,bag,compatible,crew:nil,item:nil)
    rows=A.current_state(global)
    if crew
      return :unavailable unless BASE_ITEMS.key?(crew) && H.briefed?(global) &&
        [:guard,:barrage,:boss].all? { |phase| rows[key(crew,phase)]==true }
      marker=key(crew,:tm)
    else
      return :unavailable unless rows[ENDING]==true && rows[OFFICE]==true && rows[PENNY]==true &&
                                 rows[CLAVELL]==true && ready_for_finale?(global)
      marker=REWARD
    end
    return :already_received if rows[marker]==true
    return :tm_unavailable unless compatible.call
    item ||= (crew ? BASE_ITEMS.fetch(crew).first : FINAL_ITEM)
    return :bag_full unless bag.can_add?(item,1)
    pockets=bag.pockets
    prior=Marshal.load(Marshal.dump(pockets))
    count=bag.quantity(item)
    begin
      unless bag.add_all(item,1) && bag.quantity(item)==count+1 && A.current_state(global)==rows
        pockets.replace(prior)
        return :bag_full
      end
      global.instance_variable_set(A::STORE,rows.merge(marker=>true).freeze)
    rescue StandardError
      pockets.replace(prior)
      return :reward_failed
    end
    :granted
  end

  def self.present_gift(crew=nil)
    number,move=crew ? BASE_ITEMS.fetch(crew) : [FINAL_ITEM,FINAL_MOVE]
    id=machine(GameData::Item,number,move)
    gift=reward($PokemonGlobal,$bag,-> { !id.nil? },crew:crew,item:id)
    if gift==:granted
      pbMessage(_INTL("Você recebeu a MT de {1}!",GameData::Move.get(move).name))
    elsif gift==:bag_full
      pbMessage("Abra espaço na Bolsa e volte para buscar a MT.")
    elsif gift==:tm_unavailable
      pbMessage("A MT desta recompensa ainda não está disponível. A vitória foi registrada.")
    end
    gift
  end

  def self.on_event(id,event,role,crew=nil)
    bindings={global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$game_player}
    return nil unless owned?(role,crew,$game_map,event,id,$game_player)
    if [:office,:thanks].include?(role)
      result=close_scene(role,**bindings,present:method(:present))
      if role==:thanks && [:recorded,:already_seen].include?(result)
        present_gift
      end
    else
      if role==:penny && PBDayNight.isDay?(pbGetTimeNow)
        pbMessage("Penny pediu para conversar no pátio depois de escurecer. Volte à noite.")
        return :daytime
      end
      starters=A::Fact.fact_species(A.current_state($PokemonGlobal))
      result=challenge(role,crew,**bindings,subject:$player,starter:starters && starters.to_sym,
        battle:PaldeaStarfallBattles.method(:native),clock:-> { Process.clock_gettime(Process::CLOCK_MONOTONIC) },
        heal:->(trainer) { trainer.heal_party })
      if result==:won && role==:clavell
        pbMessage("Clavell: Eu não sou Cassiopeia. Vá ao pátio da Academia à noite para encontrar quem iniciou a operação.")
      elsif result==:won && role==:penny
        pbMessage("Penny: Eu só queria que meus amigos não fossem expulsos. Obrigada por me ouvir.")
        pbMessage("Clavell: Não haverá expulsão. Vamos conversar na diretoria sobre o futuro das bases.")
      elsif role==:boss && [:won,:already_won].include?(result)
        pbMessage("Você recebeu a insígnia regional do esquadrão da Equipe Star.") if result==:won
        present_gift(crew)
      end
    end
    words={lost_retry:"Você pode tentar a batalha de novo.",briefing_required:"A Caça ao Tesouro ainda não começou.",
      all_bases_required:"Conclua as cinco bases da Equipe Star primeiro.",
      clavell_required:"Fale com o diretor na entrada da Academia primeiro.",
      penny_required:"Encontre Penny no pátio à noite primeiro.",
      office_required:"Converse com a diretoria da Academia primeiro.",
      barrage_required:"Conclua todas as ondas do desafio primeiro.",
      guard_required:"Derrote a guarda da entrada primeiro.",
      time_over:"O tempo acabou. Recomece pelas primeiras ondas.",
      unavailable:"Este encontro ainda não está disponível nesta versão.",
      unfinished:"A batalha não terminou; tente de novo."}
    pbMessage(words[result]) if words[result]
    $game_map.need_refresh=true if $game_map
    result
  end

  def self.present(role)
    if role==:office
      pbMessage("Clavell: As antigas bases serão centros de treinamento. Sobre os Pontos de Liga, conversarei com a Liga.")
      pbMessage("Penny: Fale comigo nas escadas, quando puder.")
    else
      pbMessage("Penny: Vou ajudar a Liga para compensar o que fiz. Obrigada por ter ficado do nosso lado.")
    end
    true
  end
end
PaldeaStarfall.bind!([
[:guard,:segin,8018,8,[75, 14],"Paldea: Starfall segin guard [QA]"],
[:camp_door,:segin,8018,9,[76, 13],"Paldea: Starfall segin camp_door [QA]"],
[:camp_exit,:segin,8058,1,[5, 4],"Paldea: Starfall segin camp_exit [QA]"],
[:bell,:segin,8058,2,[6, 4],"Paldea: Starfall segin bell [QA]"],
[:boss,:segin,8058,3,[7, 6],"Paldea: Starfall segin boss [QA]"]
])

PaldeaStarfall.bind!([
  [:guard,:schedar,8021,1,[33,29],"Paldea: Starfall schedar guard [QA]"],
  [:camp_door,:schedar,8021,2,[33,27],"Paldea: Starfall schedar camp_door [QA]"],
  [:camp_exit,:schedar,8059,1,[14,11],"Paldea: Starfall schedar camp_exit [QA]"],
  [:bell,:schedar,8059,2,[16,11],"Paldea: Starfall schedar bell [QA]"],
  [:boss,:schedar,8059,3,[18,18],"Paldea: Starfall schedar boss [QA]"],
  [:guard,:navi,8038,1,[56,11],"Paldea: Starfall navi guard [QA]"],
  [:camp_door,:navi,8038,2,[55,11],"Paldea: Starfall navi camp_door [QA]"],
  [:camp_exit,:navi,8060,1,[5,12],"Paldea: Starfall navi camp_exit [QA]"],
  [:bell,:navi,8060,2,[12,9],"Paldea: Starfall navi bell [QA]"],
  [:boss,:navi,8060,3,[22,9],"Paldea: Starfall navi boss [QA]"],
  [:guard,:ruchbah,8026,1,[27,12],"Paldea: Starfall ruchbah guard [QA]"],
  [:camp_door,:ruchbah,8026,2,[25,11],"Paldea: Starfall ruchbah camp_door [QA]"],
  [:camp_exit,:ruchbah,8061,1,[8,9],"Paldea: Starfall ruchbah camp_exit [QA]"],
  [:bell,:ruchbah,8061,2,[10,9],"Paldea: Starfall ruchbah bell [QA]"],
  [:boss,:ruchbah,8061,3,[12,10],"Paldea: Starfall ruchbah boss [QA]"],
  [:guard,:caph,8025,1,[55,14],"Paldea: Starfall caph guard [QA]"],
  [:camp_door,:caph,8025,2,[59,18],"Paldea: Starfall caph camp_door [QA]"],
  [:camp_exit,:caph,8062,1,[16,11],"Paldea: Starfall caph camp_exit [QA]"],
  [:bell,:caph,8062,2,[14,11],"Paldea: Starfall caph bell [QA]"],
  [:boss,:caph,8062,3,[10,14],"Paldea: Starfall caph boss [QA]"]
],append:true)
