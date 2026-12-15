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
        return :state_changed unless A.current_state(global)==rows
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
