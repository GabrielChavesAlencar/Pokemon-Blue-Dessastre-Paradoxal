# The Festival of Masks: prepare in Mossui, battle Carmine, play the physical festival
# minigame, recover Ogerpon's mask and show it to the mask maker.
module PaldeaKitakamiFestival
  D=PaldeaKitakamiDen
  A=D::A
  F=D::F
  STATE="paldea.story.teal_mask.festival.v1".freeze
  STEPS=[:none,:prepared,:duel_won,:game_won,:mask_found,:grandpa].freeze
  STYLE=:PALDEA_TEAL_STYLE_CARD
  BROKEN=:PALDEA_BROKEN_TEAL_MASK
  OWNER="PaldeaFestivalPhysical".freeze
  # 2D local adaptation: four fixed balloon sources and one basket.
  COLORS=[:red,:green,:blue,:orange].freeze
  LIMIT=70
  TEAM={
    before:[
      [:MORPEKO,16,:HUNGERSWITCH,[:THUNDERSHOCK,:POWERTRIP,:BITE,:LEER].freeze,nil].freeze,
      [:SWADLOON,16,:LEAFGUARD,[:STRUGGLEBUG,:STICKYWEB,:RAZORLEAF,:TRAILBLAZE].freeze,nil].freeze,
      [:MIGHTYENA,18,:INTIMIDATE,[:BITE,:TAKEDOWN,:HOWL,:FIREFANG].freeze,nil].freeze,
      [:POLTCHAGEIST,19,:HOSPITALITY,[:MEGADRAIN,:ASTONISH,:WITHDRAW,:STUNSPORE].freeze,nil].freeze,
    ].freeze,
    after:[
      [:MORPEKO,62,:HUNGERSWITCH,[:AURAWHEEL,:LASHOUT,:THUNDERWAVE,:SEEDBOMB].freeze,:FOCUSSASH].freeze,
      [:SWADLOON,63,:CHLOROPHYLL,[:BUGBUZZ,:STICKYWEB,:ENERGYBALL,:TRAILBLAZE].freeze,nil].freeze,
      [:MIGHTYENA,63,:INTIMIDATE,[:CRUNCH,:HOWL,:TAKEDOWN,:FIREFANG].freeze,nil].freeze,
      [:SINISTCHA,64,:HOSPITALITY,[:MATCHAGOTCHA,:SHADOWBALL,:FOULPLAY,:STUNSPORE].freeze,:OCCABERRY].freeze,
    ].freeze,
  }.freeze
  CASH={before:1064,after:3584}.freeze

  def self.phase(global)
    step=A.current_state(global).fetch(STATE,:none)
    raise ArgumentError,"Invalid Mask Festival save state" unless STEPS.include?(step)
    step
  end

  def self.place?(key,map,event,id,hero)
    row=BLUE_PALDEA_KITAKAMI_FESTIVAL[key]
    return false unless row && map && hero
    mid,xy,label=row
    map.map_id==mid && [hero.x,hero.y]==xy && F.owner?(map,event,id,label)
  end

  def self.record(global,before,to)
    return false unless A.current_state(global)==before
    global.instance_variable_set(A::STORE,before.merge(STATE=>to).freeze)
    true
  end

  def self.ready?(global,bag)
    D.ready?(global,bag) && A.current_state(global)[D::VISIT]==true
  end

  def self.register
    sample=GameData::Item.try_get(:TOWNMAP) || GameData::Item.try_get(:ROTOMCATALOG)
    return false unless sample && sample.is_key_item?
    names={STYLE=>"Cartão de Estilo Verde",BROKEN=>"Máscara Verde Danificada"}
    names.all? do |key,label|
      object=GameData::Item.try_get(key)
      if !object
        GameData::Item.register(id:key,real_name:label,real_name_plural:label,
          real_description:"Um item especial do Festival das Máscaras de Kitakami.",
          pocket:sample.pocket,price:0,consumable:false,show_quantity:false,flags:["KeyItem",OWNER])
        object=GameData::Item.try_get(key)
      end
      object && object.is_key_item? && object.pocket==sample.pocket && object.flags.include?(OWNER)
    end
  end

  def self.family(global:,map:,event:,id:,hero:,bag:,still_here:,talk:,items:)
    return :wrong_owner unless place?(:family,map,event,id,hero) && still_here.call
    return :locked unless bag && ready?(global,bag)
    before=A.current_state(global)
    now=phase(global)
    return :already_done unless [:none,:mask_found].include?(now)
    return :missing_mask if now==:mask_found && !bag.has?(BROKEN)
    if now==:none
      return :unavailable unless items.call && (bag.has?(STYLE) || bag.add(STYLE))
      return :not_finished unless talk.call(:prepare)
      return :wrong_owner unless still_here.call && place?(:family,map,event,id,hero)
      return record(global,before,:prepared) ? :prepared : :not_finished
    end
    return :not_finished unless talk.call(:lore)
    return :wrong_owner unless still_here.call && place?(:family,map,event,id,hero) && A.current_state(global)==before
    return :unavailable unless bag.remove(BROKEN)
    begin
      return :grandpa if record(global,before,:grandpa)
    rescue StandardError
      bag.add(BROKEN)
      raise
    end
    bag.add(BROKEN)
    :not_finished
  end

  def self.challenge(global:,map:,event:,id:,hero:,bag:,player:,still_here:,battle:)
    return :wrong_owner unless place?(:carmine,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag) && phase(global)==:prepared && bag.has?(STYLE)
    return :need_pokemon unless player && player.party.any? { |mon| mon.able? }
    return :busy if @battle
    before=A.current_state(global)
    profile=D::G.base_ending?(global) ? :after : :before
    money=player.money
    @battle=true
    begin
      verdict=battle.call(profile,TEAM.fetch(profile))
      return :unfinished unless [1,2].include?(verdict) && still_here.call && A.current_state(global)==before
      if verdict==2
        player.heal_party if player.party.none? { |mon| mon.able? }
        return :lost
      end
      begin
        player.money=money+CASH.fetch(profile)
        return :duel_won if record(global,before,:duel_won)
      rescue StandardError
        player.money=money
        raise
      end
      player.money=money
      :unfinished
    ensure
      @battle=false
    end
  end

  def self.round(kind,global:,map:,event:,id:,hero:,bag:,now:,still_here:)
    return :wrong_owner unless place?(kind,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag) && phase(global)==:duel_won
    return :expired unless now.is_a?(Numeric)
    run=@round
    if kind==:booth
      if !run || run[:global]!=global || now>run[:expires]
        @round={global:global,expires:now+LIMIT,colors:[]}
        return :started
      end
      return :incomplete unless COLORS.all? { |color| run[:colors].include?(color) }
      before=A.current_state(global)
      @round=nil
      return record(global,before,:game_won) ? :game_won : :incomplete
    end
    return :expired unless run && run[:global]==global && now<=run[:expires] && COLORS.include?(kind)
    return :already_popped if run[:colors].include?(kind)
    run[:colors]<<kind
    :popped
  end

  def self.mask(global:,map:,event:,id:,hero:,bag:,still_here:,talk:,items:)
    return :wrong_owner unless still_here.call && place?(:ogerpon,map,event,id,hero)
    before=A.current_state(global)
    return :locked unless ready?(global,bag) && phase(global)==:game_won
    return :not_finished unless talk.call==true && still_here.call && place?(:ogerpon,map,event,id,hero) &&
                               A.current_state(global)==before
    return :unavailable unless items.call && (bag.has?(BROKEN) || bag.add(BROKEN))
    record(global,before,:mask_found) ? :mask_found : :not_finished
  end

  def self.live(id,event)
    map=$game_map
    {global:$PokemonGlobal,map:map,event:event,id:id,hero:$game_player,bag:$bag,
     still_here:-> { $game_map.equal?(map) && !$game_temp.in_battle && !$game_temp.player_transferring }}
  end

  def self.scene(id,event,kind)
    ctx=live(id,event)
    case kind
    when :family
      if defined?(PaldeaKitakamiCrystal) && PaldeaKitakamiCrystal.ready?(ctx[:global],ctx[:bag]) &&
         [nil,:cluster].include?(PaldeaKitakamiCrystal.phase(ctx[:global]))
        return PaldeaKitakamiCrystal.on_scene(id,event,:family)
      end
      family(**ctx,items:method(:register),talk:-> (which) {
        if which==:prepare
          pbMessage("Avó: Este é seu Cartão de Estilo Verde. Venha participar do Festival das Máscaras!")
        else
          pbMessage("Avô: A lenda que contamos mudou com o tempo. Ogerpon perdeu seu amigo tentando proteger as máscaras dos três ladrões.")
          pbMessage("Avô: Vou guardar a máscara e descobrir como consertá-la. Volte ao trabalho de campo com Kieran.")
        end
        true
      })
    when :carmine
      result=challenge(**ctx,player:$player,battle:-> (profile,roster) {
        PaldeaMossuiRuntime.battle(profile,roster,version:1,prompt:"Carmine: Não achei uma máscara extra. Quer batalhar antes de irmos ao festival?")
      })
      pbMessage("Carmine: A festa é no salão. O Kieran quer jogar nas barracas.") if result==:duel_won
      result
    when :ogerpon
      mask(**ctx,items:method(:register),talk:-> {
        pbMessage("A pequena figura mascarada se assusta com a chegada de Carmine e foge. A máscara caiu na escada.")
        pbMessage("Carmine: Vamos mostrar esta máscara ao meu avô.")
        true
      })
    else
      result=round(kind,**ctx,now:Process.clock_gettime(Process::CLOCK_MONOTONIC))
      case result
      when :started then pbMessage("Estoure um balão de cada cor e volte à cesta em até 70 segundos.")
      when :incomplete then pbMessage("Ainda falta uma cor para completar a cesta.")
      when :game_won
        if GameData::Item.exists?(:EXPCHARM) && !$bag.has?(:EXPCHARM)
          $bag.add(:EXPCHARM)
        end
        pbMessage("Você completou o desafio das quatro frutas. Há alguém com uma máscara perto da escada.")
      end
      result
    end
  end
end

PaldeaKitakamiFestival.register if defined?(GameData::Item)
