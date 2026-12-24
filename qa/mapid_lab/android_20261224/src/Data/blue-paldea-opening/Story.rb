# A03 source seam only. No save registration, actor placement, inventory, Game.exe or live event.
module PaldeaFirstPartnerFact
  KEY="paldea.sv.first_partner".freeze
  SCHEMA="paldea-sv-first-partner-1".freeze
  MAP=8000
  OWNER="paldea:sv:cabo_poco:clavell:first_partner".freeze
  SCENE="nemona_house_exterior".freeze
  SPECIES=%w[SPRIGATITO FUECOCO QUAXLY].map(&:freeze).freeze
  FACT_KEYS=%w[schema species origin map].sort.freeze

  Owner=Struct.new(:role,:map,:scene,:phase,:native_event,keyword_init:true)
  Attempt=Struct.new(:owner,:event,:selection,:used,keyword_init:true)
  Confirmed=Struct.new(:attempt,:event,:species,keyword_init:true)
  PreparedGrant=Struct.new(:attempt,:event,:species,:native_award,:destination,keyword_init:true)
  Bundle=Struct.new(:campaign_state,:prepared_native_grant,:status,keyword_init:true)

  def self.fact_species(rows)
    return nil unless rows.is_a?(Hash) && rows.key?(KEY)
    fact=rows.fetch(KEY)
    unless fact.is_a?(Hash) && fact.keys.all? { |k| k.is_a?(String) } &&
           fact.keys.sort==FACT_KEYS && fact["schema"]==SCHEMA && fact["origin"]==OWNER &&
           fact["map"].is_a?(Integer) && fact["map"]==MAP && SPECIES.include?(fact["species"])
      raise ArgumentError,"unknown or malformed Paldea first-partner fact; no inference"
    end
    fact.fetch("species")
  end

  def self.correct_owner?(o)
    o.instance_of?(Owner) && o.role==OWNER && o.map==MAP && o.scene==SCENE &&
      o.phase==:initial_offer_pending && !o.native_event.nil?
  end

  def self.begin_attempt(rows,owner)
    return nil unless correct_owner?(owner) && rows.is_a?(Hash) && fact_species(rows).nil?
    Attempt.new(owner:owner,event:owner.native_event,selection:nil,used:false)
  end

  def self.owns?(attempt,owner)
    attempt.instance_of?(Attempt) && attempt.owner.equal?(owner) && correct_owner?(owner) &&
      attempt.event.equal?(owner.native_event) && attempt.used.equal?(false)
  end

  def self.confirm_native_option(attempt,owner,species)
    return nil unless owns?(attempt,owner) && attempt.selection.nil?
    # No: close the offered attempt. The event may offer anew but not reuse this callback.
    unless SPECIES.include?(species)
      attempt.used=true
      return nil
    end
    exact=SPECIES.fetch(SPECIES.index(species))
    receipt=Confirmed.new(attempt:attempt,event:attempt.event,species:exact).freeze
    attempt.selection=receipt
    receipt
  end

  def self.stage(rows,attempt,owner,choice,grant)
    return nil unless rows.is_a?(Hash) && fact_species(rows).nil? && owns?(attempt,owner) &&
      choice.instance_of?(Confirmed) && attempt.selection.equal?(choice) &&
      choice.attempt.equal?(attempt) && choice.event.equal?(attempt.event) &&
      grant.instance_of?(PreparedGrant) && grant.attempt.equal?(attempt) &&
      grant.event.equal?(attempt.event) && grant.species==choice.species &&
      grant.destination==:starting_party && !grant.native_award.nil?
    # Invalidate the menu frame before returning the proposed transaction. This does not grant
    # any monster or mutate a campaign. Future owner must atomically consume this *pair*.
    attempt.used=true
    fact={"schema"=>SCHEMA,"species"=>choice.species,"origin"=>OWNER,"map"=>MAP}.freeze
    Bundle.new(campaign_state:rows.merge(KEY=>fact).freeze,
               prepared_native_grant:grant.native_award,status: :awaiting_atomic_native_commit).freeze
  end
end

# Candidate event adapter for Map8000. Loading it does not register an
# event, touch a save, add a Pokémon, or unlock a route.
module PaldeaOpeningStarter
  Fact=PaldeaFirstPartnerFact
  STORE=:@blue_paldea_sv_opening_v1
  EVENT_NAMES={
    :intro=>"Paldea: Clavell presents partners [QA]",
    :choice=>"Paldea: Clavell at Nemona's yard [QA]"
  }.freeze
  OFFERS=["Sprigatito","Fuecoco","Quaxly"].freeze
  ACTORS=Fact::SPECIES.map { |s| "Paldea: physical #{s} [QA]".freeze }.freeze
  LOCKED_OUTCOME="O diretor ainda não apresentou os iniciais."
  LEVEL=5
  STARTER_LOADOUT={
    SPRIGATITO:[:OVERGROW,[:SCRATCH,:TAILWHIP,:LEAFAGE].freeze].freeze,
    FUECOCO:[:BLAZE,[:TACKLE,:LEER,:EMBER].freeze].freeze,
    QUAXLY:[:TORRENT,[:POUND,:GROWL,:WATERGUN].freeze].freeze
  }.freeze

  def self.build_first_partner(species,level,player)
    ability,ids=STARTER_LOADOUT.fetch(species)
    return nil unless level==LEVEL && GameData::Ability.exists?(ability) &&
                      ids.all? { |id| GameData::Move.exists?(id) }
    pokemon=Pokemon.new(species,level,player)
    # Author only the regional gift. The donor's species and moves tables
    # stay unchanged for wild encounters, past saves and other regions.
    pokemon.ability=ability
    pokemon.moves.replace(ids.map { |id| Pokemon::Move.new(id) })
    return nil unless pokemon.ability_id==ability && pokemon.moves.map(&:id)==ids
    pokemon.record_first_moves if pokemon.respond_to?(:record_first_moves)
    pokemon
  end

  def self.current_state(global)
    value=global.instance_variable_get(STORE)
    return {}.freeze if value.nil?
    raise ArgumentError,"Unknown Paldea opening save schema" unless value.is_a?(Hash)
    Fact.fact_species(value)
    value
  end

  def self.valid_owner?(map,event_id,event,kind,index=nil)
    return false unless map && map.map_id==Fact::MAP && event_id.is_a?(Integer) && event_id>0 && event
    # Accept only the current map's live Game_Event and the exact assigned role.
    # Map Rpg data uses Game_Event#name in the donor.
    expected=kind==:physical ? (index.is_a?(Integer) && (0...ACTORS.length).cover?(index) && ACTORS[index]) : EVENT_NAMES.fetch(kind)
    !!expected && map.events[event_id].equal?(event) && event.respond_to?(:name) && event.name==expected
  end

  def self.record_intro(global:,map:,event_id:,event:)
    return :wrong_owner unless valid_owner?(map,event_id,event,:intro)
    rows=current_state(global)
    return :already_introduced if rows["intro"]==true
    global.instance_variable_set(STORE,rows.merge("intro"=>true).freeze)
    :introduced
  end

  # UI uses indices 0–2 and sends nil for a declined prompt. The adapter must
  # run only from the verified yard event after Clavell's introduction.
  def self.select(global:,player:,map:,event_id:,event:,index:,build:,kind: :choice)
    return :wrong_owner unless valid_owner?(map,event_id,event,kind,index)
    rows=current_state(global)
    return :already_chosen if Fact.fact_species(rows)
    return :intro_required unless rows["intro"]==true
    return :cancelled unless index.is_a?(Integer) && (0...OFFERS.length).cover?(index)
    party=player.party
    return :unexpected_party unless party.is_a?(Array) && party.empty?
    return :busy if @grant_in_progress
    @grant_in_progress=true
    begin
      owner=Fact::Owner.new(role:Fact::OWNER,map:Fact::MAP,scene:Fact::SCENE,
                            phase: :initial_offer_pending,native_event:event)
      attempt=Fact.begin_attempt(rows,owner)
      species=Fact::SPECIES.fetch(index)
      choice=Fact.confirm_native_option(attempt,owner,species)
      begin
        pokemon=build.call(species.to_sym,LEVEL,player)
      rescue StandardError
        return :grant_failed
      end
      return :grant_failed unless pokemon && pokemon.respond_to?(:species) && pokemon.respond_to?(:level) &&
                                  pokemon.species.to_s==species && pokemon.level==LEVEL
      grant=Fact::PreparedGrant.new(attempt:attempt,event:event,species:species,
            native_award:pokemon,destination: :starting_party)
      accepted=Fact.stage(rows,attempt,owner,choice,grant)
      return :grant_failed unless accepted && current_state(global)==rows && player.party.equal?(party) && party.empty? &&
                                  valid_owner?(map,event_id,event,kind,index)
      begin
        party << accepted.prepared_native_grant
        global.instance_variable_set(STORE,accepted.campaign_state)
      rescue StandardError
        party.pop if party.last.equal?(pokemon)
        return :grant_failed
      end
      :granted
    ensure
      @grant_in_progress=false
    end
  end

  # Leave Pokédex registration for the actual Pokédex story event after the
  # beach battle. No PC deposit: a Paldea new game must receive its partner
  # in an empty party and this transaction never overwrites any Pokémon.
  def self.offer_menu(event_id, event)
    map=$game_map
    return :wrong_owner unless valid_owner?(map,event_id,event,:choice)
    state=current_state($PokemonGlobal)
    return :already_chosen if Fact.fact_species(state)
    return :intro_required unless state["intro"]==true
    choices=OFFERS+["Agora não"]
    index=pbMessage("Qual Pokémon vai viajar com você?",choices,4)
    if index.is_a?(Integer) && (0...OFFERS.length).cover?(index)
      confirmed=pbMessage("Quer escolher #{OFFERS.fetch(index)}?",["Sim","Não"],2)
      index=nil unless confirmed==0
    end
    select(global:$PokemonGlobal,player:$player,map:$game_map,event_id:event_id,event:event,index:index,
           build: method(:build_first_partner))
  end

  def self.offer_physical(event_id,event)
    i=event.respond_to?(:name) ? ACTORS.index(event.name) : nil
    return :wrong_owner unless valid_owner?($game_map,event_id,event,:physical,i)
    rows=current_state($PokemonGlobal)
    return :already_chosen if Fact.fact_species(rows)
    if rows["intro"]!=true
      pbMessage(LOCKED_OUTCOME)
      return :intro_required
    end
    return :cancelled unless pbMessage("Quer escolher #{OFFERS.fetch(i)}?",["Sim","Não"],2)==0
    run=select(global:$PokemonGlobal,player:$player,map:$game_map,event_id:event_id,event:event,index:i,
          kind: :physical,build: method(:build_first_partner))
    if run==:granted
      # The party + save transaction remains authoritative. The event flags
      # only hide all three stage actors after a successful choice.
      $game_map.events.each do |id,actor|
        next unless actor.respond_to?(:name) && ACTORS.include?(actor.name)
        $game_self_switches[[$game_map.map_id,id,"A"]]=true
      end
      $game_map.need_refresh=true
    end
    run
  end

end

# Ordered opening events; no mock intro credit, no save when a trigger is wrong.
module PaldeaOpeningIntro
  A=PaldeaOpeningStarter
  SPECS={
    :mom=>[8027,"Paldea: Mom at home [QA]",nil,"mom_met"],
    :gear=>[8027,"Paldea: bag and hat by the bed [QA]","mom_met","gear_ready"],
    :clavell=>[8000,A::EVENT_NAMES.fetch(:intro),"gear_ready","intro"],
  }.freeze
  LINES={
    :mom=>"Mãe: O diretor veio dar as boas-vindas. Pegue sua mochila e seu chapéu antes de sair.",
    :gear=>"Você se prepara para o primeiro dia na Academia.",
    :clavell=>"Clavell: Estes são Sprigatito, Fuecoco e Quaxly. Vamos à casa da Nemona para você escolher com calma."
  }.freeze

  def self.valid?(map,id,event,phase)
    expected=SPECS[phase]
    expected && map && event && id.is_a?(Integer) && id>0 &&
      map.map_id==expected[0] && map.events[id].equal?(event) &&
      event.respond_to?(:name) && event.name==expected[1]
  end

  def self.advance(global:,map:,id:,event:,phase:,display:)
    return :wrong_owner unless valid?(map,id,event,phase)
    _,_,previous,key=SPECS.fetch(phase)
    rows=A.current_state(global)
    return :already_done if rows[key]==true
    return :earlier_scene_required if previous && rows[previous]!=true
    display.call(LINES.fetch(phase))
    return :owner_changed unless valid?(map,id,event,phase) && A.current_state(global)==rows
    if phase==:clavell
      return A.record_intro(global:global,map:map,event_id:id,event:event)
    end
    global.instance_variable_set(A::STORE,rows.merge(key=>true).freeze)
    :done
  end
end

# Only called by the isolated map events; no automatic scene credit.
module PaldeaOpeningIntroCue
  def self.run(id,event,phase)
    result=PaldeaOpeningIntro.advance(global:$PokemonGlobal,map:$game_map,id:id,event:event,phase:phase,
                                       display: ->(line) { pbMessage(line) })
    if result==:earlier_scene_required
      text=phase==:gear ? "Fale com sua mãe primeiro." : "Volte para casa e pegue a mochila e o chapéu."
      pbMessage(text)
    end
    result
  end
end

# First battle only. The Mesagoza gate's Pawmi, Tera Orb and ranks are not used.
module PaldeaOpeningBeachBattle
  A=PaldeaOpeningStarter
  NAME="Paldea: Nemona first beach battle [QA]".freeze
  TYPE=:PALDEAN_SV_NEMONA
  LEVEL=5
  PAYOUT=300
  ROSTERS={
    "SPRIGATITO"=>[:QUAXLY,:TORRENT,[:POUND,:GROWL,:WATERGUN].freeze].freeze,
    "FUECOCO"=>[:SPRIGATITO,:OVERGROW,[:SCRATCH,:TAILWHIP,:LEAFAGE].freeze].freeze,
    "QUAXLY"=>[:FUECOCO,:BLAZE,[:TACKLE,:LEER,:EMBER].freeze].freeze,
  }.freeze

  def self.owner?(map,event,id)
    map && event && map.map_id==8000 && id.is_a?(Integer) && id>0 &&
      map.events[id].equal?(event) && event.name==NAME
  end

  def self.rest_to_start(player)
    player.party.each(&:heal)
  end

  def self.grant_dex(player)
    player.party.each do |pokemon|
      player.pokedex.register(pokemon)
      player.pokedex.set_owned(pokemon.species)
    end
    player.has_pokedex=true
    true
  end

  def self.apply_result(global,player,rows,decision)
    verdict={1=>"win",2=>"loss"}[decision]
    return :unfinished unless verdict
    before=player.money
    begin
      player.money=before+PAYOUT if verdict=="win"
      global.instance_variable_set(A::STORE,rows.merge("nemona_beach_result"=>verdict).freeze)
    rescue StandardError
      player.money=before
      raise
    end
    verdict=="win" ? :won : :lost
  end

  def self.run(global:,player:,map:,event:,id:,battle:,dex:,heal:)
    return :wrong_owner unless owner?(map,event,id)
    return :busy if @running
    rows=A.current_state(global)
    species=A::Fact.fact_species(rows)
    return :starter_required unless ROSTERS.key?(species)
    return :already_finished if rows["nemona_beach_dex"]==true
    @running=true
    begin
      result=:dex_recovered
      unless %w[win loss].include?(rows["nemona_beach_result"])
        decision=battle.call(*ROSTERS.fetch(species))
        return :owner_changed unless owner?(map,event,id) && A.current_state(global)==rows
        result=apply_result(global,player,rows,decision)
        return result if result==:unfinished
      end
      # As in Scarlet/Violet, a legitimate loss continues the story without a
      # blackout. Reloading after a partial handoff cannot replay the battle.
      heal.call(player)
      return :pending_dex unless dex.call(player)==true
      now=A.current_state(global)
      global.instance_variable_set(A::STORE,now.merge("nemona_beach_dex"=>true).freeze)
      result
    ensure
      @running=false
    end
  end

  def self.native_battle(species,ability,moves)
    return nil if BattleCreationHelperMethods.skip_battle?
    return nil unless GameData::Ability.exists?(ability)
    party=[{species:species,level:LEVEL,ability:ability,ability_index:0,moves:moves.dup,gender:0,no_tera:true}]
    spec=GameData::Trainer.new({id:[TYPE,"Nemona",0],trainer_type:TYPE,real_name:"Nemona",
                                version:0,items:[],pokemon:party})
    trainer=spec.to_trainer
    # This battle owns a single authored opponent. The compiled donor may
    # use regional/hidden defaults (e.g. Sprigatito with Protean); keep the
    # Scarlet/Violet roster without rewriting global species data.
    foe=trainer.party.first
    return nil unless trainer.party.length==1 && foe.species==species && foe.level==LEVEL
    foe.ability=ability
    return nil unless foe.ability_id==ability
    setBattleRule("single")
    setBattleRule("canLose")
    setBattleRule("cannotRun")
    setBattleRule("noPartner")
    setBattleRule("noMoney")
    setBattleRule("outcomeVar",0)
    TrainerBattle.start_core(trainer)
  end

  def self.on_interact(id,event)
    result=run(global:$PokemonGlobal,player:$player,map:$game_map,event:event,id:id,
               battle: ->(s,a,m) {
                 pbMessage("Nemona: Vamos experimentar o que nossos parceiros conseguem fazer?")
                 native_battle(s,a,m)
               }, dex: ->(player) {
                 pbMessage("Nemona: Adicionei a Pokédex ao seu Rotom Phone. Ela vai ajudar na sua jornada.")
                 grant_dex(player)
               },heal: method(:rest_to_start))
    if result==:starter_required
      pbMessage("Nemona: Escolha seu primeiro parceiro antes da nossa batalha.")
    elsif result==:already_finished
      pbMessage("Nemona: Vamos nos encontrar perto da saída.")
    end
    result
  end
end

# Paldea-only QA rewards; no registration or writes merely by loading this file.
module PaldeaOpeningFarewell
  A=PaldeaOpeningStarter
  ITEM=:PALDEA_MOM_SANDWICH
  POTION=:POTION
  CASH=10_000
  SCENE="Paldea: Mom's farewell [QA]".freeze
  GATES={8000=>"Paldea: gate to Poco Path [QA]",8028=>"Paldea: return to Cabo Poco [QA]"}.freeze

  def self.register_lunch
    keys=GameData::Item.get(:BICYCLE)
    raise "No native key-item pocket" unless keys.is_key_item?
    if GameData::Item.exists?(ITEM)
      thing=GameData::Item.get(ITEM)
      raise "Paldea item registration collision" unless thing.has_flag?("PaldeaOpeningLunch") &&
                                                       thing.is_key_item? && thing.pocket==keys.pocket
      return ITEM
    end
    GameData::Item.register({
      id:ITEM,real_name:"Sanduíche da Mãe",real_name_plural:"Sanduíches da Mãe",
      real_description:"Um lanche preparado para seu primeiro dia na Academia.",
      pocket:keys.pocket,price:0,sell_price:0,consumable:false,flags:["KeyItem","PaldeaOpeningLunch"]
    })
    ITEM
  end

  def self.owner?(map,event,id,expected)
    !!expected && map && event && id.is_a?(Integer) && id>0 && map.events[id].equal?(event) &&
      event.respond_to?(:name) && event.name==expected
  end

  def self.finished?(global)
    rows=A.current_state(global)
    !!(A::Fact.fact_species(rows) && %w[win loss].include?(rows["nemona_beach_result"]) &&
      rows["nemona_beach_dex"]==true && rows["mom_farewell"]==true)
  end

  def self.claim(global:,player:,bag:,map:,event:,id:,registration:)
    return :wrong_owner unless map && map.map_id==8000 && owner?(map,event,id,SCENE)
    rows=A.current_state(global)
    return :beach_required unless A::Fact.fact_species(rows) && %w[win loss].include?(rows["nemona_beach_result"]) &&
                                  rows["nemona_beach_dex"]==true
    return :already_delivered if rows["mom_farewell"]==true
    return :item_unavailable unless registration.call==ITEM
    return :unexpected_lunch unless bag.quantity(ITEM)==0
    return :bag_full unless bag.can_add?(POTION,5) && bag.can_add?(ITEM,1)
    pockets=bag.pockets
    previous=Marshal.load(Marshal.dump(pockets))
    money=player.money
    potions=bag.quantity(POTION)
    begin
      unless bag.add_all(POTION,5) && bag.add_all(ITEM,1) && bag.quantity(ITEM)==1 &&
             bag.quantity(POTION)==potions+5
        pockets.replace(previous)
        return :bag_full
      end
      player.money=money+CASH
      if player.money!=money+CASH
        pockets.replace(previous)
        player.money=money
        return :cash_capacity
      end
      global.instance_variable_set(A::STORE,rows.merge("mom_farewell"=>true).freeze)
    rescue StandardError
      pockets.replace(previous)
      player.money=money
      return :delivery_failed
    end
    :delivered
  end

  def self.on_farewell(id,event)
    result=claim(global:$PokemonGlobal,player:$player,bag:$bag,map:$game_map,event:event,id:id,
                 registration: method(:register_lunch))
    case result
    when :delivered
      pbMessage("Mãe: Leve um sanduíche, cinco Poções e dinheiro para o primeiro dia. Cuide bem do seu parceiro!")
    when :bag_full
      pbMessage("Mãe: Abra espaço na bolsa e fale comigo de novo. Guardei seus presentes.")
    end
    result
  end

  def self.gate_ready?(id,event)
    owner?($game_map,event,id,GATES[$game_map.map_id]) && finished?($PokemonGlobal)
  end
end

# Scarlet/Violet first wild encounter; isolated QA, real wild capture path.
module PaldeaOpeningCapture
  A=PaldeaOpeningStarter
  F=PaldeaOpeningFarewell
  MAP=8028
  NPC="Paldea: Nemona catching tutorial [QA]".freeze
  SPECIES=:LECHONK
  LEVEL=3
  MOVES=[:TACKLE,:TAILWHIP].freeze
  BALL=:POKEBALL
  READY="poco_tutorial_initial_balls".freeze
  CAUGHT="poco_tutorial_caught".freeze
  DONE="poco_tutorial_completed".freeze

  def self.finished?(global)
    rows=A.current_state(global)
    F.finished?(global) && rows[READY]==true && rows[CAUGHT]==true && rows[DONE]==true
  end

  def self.grant(bag,count)
    before=bag.quantity(BALL)
    return false unless bag.can_add?(BALL,count)
    pockets=bag.pockets
    copy=Marshal.load(Marshal.dump(pockets))
    ok=bag.add_all(BALL,count) && bag.quantity(BALL)==before+count
    pockets.replace(copy) unless ok
    ok
  rescue StandardError
    pockets.replace(copy) if pockets && copy
    false
  end

  def self.mark(global,key)
    global.instance_variable_set(A::STORE,A.current_state(global).merge(key=>true).freeze)
  end

  def self.run(global:,bag:,map:,event:,id:,battle:,announce:,recover:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,NPC)
    return :farewell_required unless F.finished?(global)
    return :already_done if finished?(global)
    return :busy if @running
    @running=true
    begin
      rows=A.current_state(global)
      unless rows[READY]==true
        return :initial_bag_full unless grant(bag,5)
        mark(global,READY)
        announce.call(:initial)
      end
      unless A.current_state(global)[CAUGHT]==true
        # QA retry support for an unsuccessful catch, without another five-ball gift.
        if bag.quantity(BALL)==0
          return :initial_bag_full unless grant(bag,1)
          announce.call(:retry_ball)
        end
        result=battle.call
        unless result==4
          recover.call if result==2
          return :retry
        end
        mark(global,CAUGHT)
      end
      return :extra_bag_full unless grant(bag,10)
      mark(global,DONE)
      :done
    ensure
      @running=false
    end
  end

  def self.native_battle
    return nil if BattleCreationHelperMethods.skip_battle?
    return nil unless GameData::Species.exists?(SPECIES) && $player.party.any?(&:able?)
    return nil unless MOVES.all? { |id| GameData::Move.exists?(id) }
    # This tutorial owns one authored Lechonk. The general donor can give
    # TM/endgame moves to level-three encounters; do not change species data.
    pokemon=Pokemon.new(SPECIES,LEVEL)
    pokemon.moves.replace(MOVES.map { |id| Pokemon::Move.new(id) })
    pokemon.record_first_moves if pokemon.respond_to?(:record_first_moves)
    setBattleRule("single")
    setBattleRule("canLose")
    setBattleRule("cannotRun")
    setBattleRule("noPartner")
    setBattleRule("outcomeVar",0)
    # Design exception for this one story tutorial: the pinned donor's
    # normal catch loop performs one shake where a catch requires four.
    # Use DBK's per-battle rule, not the demo rule that skips storage.
    # A real Poké Ball and a real native outcome are still required.
    setBattleRule("alwaysCapture")
    WildBattle.start_core(pokemon)
  end

  def self.on_interact(id,event)
    result=run(global:$PokemonGlobal,bag:$bag,map:$game_map,event:event,id:id,battle:method(:native_battle),
      recover: -> { $player.party.each(&:heal) },
      announce: ->(cue) {
        pbMessage(cue==:initial ?
          "Nemona: Aqui estão cinco Poké Bolas! Enfraqueça o Lechonk e escolha uma Poké Bola na Bolsa." :
          "Nemona: Você ficou sem Poké Bolas. Use esta para tentar de novo.")
      })
    case result
    when :done
      pbMessage("Nemona: Boa captura! Leve mais dez Poké Bolas. A gente se encontra no farol!")
    when :retry
      pbMessage("Nemona: Vamos tentar de novo? Fale comigo quando estiver pronto.")
    when :initial_bag_full,:extra_bag_full
      pbMessage("Nemona: Abra espaço na Bolsa e fale comigo. Guardei suas Poké Bolas.")
    end
    result
  end
end

# First contact in the lower cove; no capture, mount or Poké Ball is granted.
module PaldeaOpeningCove
  A=PaldeaOpeningStarter
  F=PaldeaOpeningFarewell
  C=PaldeaOpeningCapture
  MAP=8028
  NAME="Paldea: companion in the lower cove [QA]".freeze
  VARIANTS={"scarlet"=>:KORAIDON,"violet"=>:MIRAIDON}.freeze
  VERSION="poco_rescue_version".freeze
  FED="poco_rescue_sandwich".freeze
  ACTOR="poco_rescue_companion".freeze

  def self.companion(global)
    rows=A.current_state(global)
    VARIANTS[rows[VERSION]]
  end

  def self.fed?(global)
    rows=A.current_state(global)
    c=companion(global)
    C.finished?(global) && c && rows[FED]==true && rows[ACTOR]==c.to_s
  end

  def self.contact(global:,bag:,map:,event:,id:,edition:,species_available:,accept:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,NAME)
    return :tutorial_required unless C.finished?(global)
    return :busy if @inside
    rows=A.current_state(global)
    stored=rows[VERSION]
    return :edition_conflict if stored && edition && stored!=edition
    chosen=stored || edition
    species=VARIANTS[chosen]
    return :edition_required unless species && species_available.call(species)
    return :already_fed if fed?(global)
    @inside=true
    begin
      return :missing_sandwich unless bag.quantity(F::ITEM)==1
      return :postponed unless accept.call(species)
      return :state_changed unless A.current_state(global)==rows && bag.quantity(F::ITEM)==1
      pockets=bag.pockets
      copy=Marshal.load(Marshal.dump(pockets))
      begin
        unless bag.remove(F::ITEM,1) && bag.quantity(F::ITEM)==0
          pockets.replace(copy)
          return :delivery_failed
        end
        next_rows=rows.merge(VERSION=>chosen,ACTOR=>species.to_s,FED=>true).freeze
        global.instance_variable_set(A::STORE,next_rows)
      rescue StandardError
        pockets.replace(copy)
        return :delivery_failed
      end
      :fed
    ensure
      @inside=false
    end
  end
end

# Physical story bindings for the isolated approved-map QA corridor.
# Until a regional start option exists, the edition prompt belongs to QA only.
module PaldeaOpeningCovePath
  V=PaldeaOpeningCove
  A=V::A
  F=V::F
  C=V::C
  DESCENT="Paldea: cliff discovery [QA]".freeze
  RETREAT="Paldea: temporary cove return [QA]".freeze
  THRESHOLDS={8028=>"Paldea: lower mouth to Inlet Grotto [QA]",
              8029=>"Paldea: lower mouth to Poco Path [QA]"}.freeze
  CHOICES=["Scarlet (Koraidon)","Violet (Miraidon)","Agora não"].freeze

  def self.bind_edition(global,edition,available)
    return false unless C.finished?(global)
    rows=A.current_state(global)
    candidate=V::VARIANTS[edition]
    return false unless candidate && available.call(candidate)
    return rows[V::VERSION]==edition if rows.key?(V::VERSION)
    global.instance_variable_set(A::STORE,rows.merge(V::VERSION=>edition).freeze)
    true
  end

  def self.owned?(map,event,id,name)
    map && F.owner?(map,event,id,name)
  end

  def self.descend?(id,event)
    map=$game_map
    global=$PokemonGlobal
    return false unless map && map.map_id==V::MAP && owned?(map,event,id,DESCENT)
    unless C.finished?(global)
      pbMessage("Volte para falar com Nemona antes de investigar o barulho.")
      return false
    end
    actors=map.events.select { |_,actor| actor.name==V::NAME }.to_a
    return false unless actors.length==1
    actor_id,=actors.first
    edition=A.current_state(global)[V::VERSION]
    if edition.nil?
      index=pbMessage("Qual versão você quer testar nesta história de Paldea?",CHOICES,3)
      return false unless index==0 || index==1
      edition=%w[scarlet violet][index]
    end
    unless bind_edition(global,edition,->(species) { GameData::Species.exists?(species) })
      pbMessage("O companheiro desta versão não está disponível nesta cópia de teste.")
      return false
    end
    $game_self_switches[[V::MAP,actor_id,"A"]]=(edition=="scarlet")
    $game_self_switches[[V::MAP,actor_id,"B"]]=(edition=="violet")
    map.need_refresh=true
    pbMessage("Um grito ecoa da enseada. Ao se aproximar, você escorrega pelo barranco.")
    true
  end

  def self.retreat?(id,event)
    map=$game_map
    return false unless map && map.map_id==V::MAP && owned?(map,event,id,RETREAT) &&
                        C.finished?($PokemonGlobal) && V.companion($PokemonGlobal)
    pbMessage("Voltar à trilha por enquanto? (Cópia de teste)",["Sim","Não"],2)==0
  end

  def self.contact(id,event)
    return :wrong_owner unless $game_map && $game_map.map_id==V::MAP &&
                               owned?($game_map,event,id,V::NAME)
    return :tutorial_required unless C.finished?($PokemonGlobal)
    F.register_lunch
    result=V.contact(global:$PokemonGlobal,bag:$bag,map:$game_map,event:event,id:id,
      edition:nil,species_available:->(species) { GameData::Species.exists?(species) },
      accept:->(species) {
        name=GameData::Species.get(species).name
        pbMessage("#{name} parece sem forças. Oferecer o sanduíche da Mãe?",["Sim","Não"],2)==0
      })
    case result
    when :fed
      pbMessage("O Pokémon come o sanduíche, recupera as forças e segue em direção à gruta.")
    when :missing_sandwich
      pbMessage("O sanduíche da Mãe não está na Bolsa.")
    end
    result
  end

  def self.mouth_ready?(global,map,event,id)
    map && owned?(map,event,id,THRESHOLDS[map.map_id]) && V.fed?(global)
  end

  def self.mouth?(id,event)
    return true if mouth_ready?($PokemonGlobal,$game_map,event,id)
    pbMessage("A passagem ainda está fechada.")
    false
  end
end

# Grotto story order in the approved map. The Houndoom confrontation is a
# rescue scene, never a winnable battle, capture, reward or early mount grant.
module PaldeaOpeningGrotto
  V=PaldeaOpeningCove
  A=V::A
  F=V::F
  MAP=8029
  FIELD="inlet_grotto_story_phase".freeze
  ROLES=[
    "Paldea: guide breaks first rock [QA]",
    "Paldea: guide disperses Houndour [QA]",
    "Paldea: guide breaks second rock [QA]",
    "Paldea: Houndoom rescue [QA]"
  ].map(&:freeze).freeze

  def self.record(global:,map:,event:,id:,index:,scene:)
    return :wrong_owner unless map && map.map_id==MAP && index.is_a?(Integer) &&
                               index>=0 && F.owner?(map,event,id,ROLES[index])
    return :cove_required unless V.fed?(global)
    return :busy if @inside
    rows=A.current_state(global)
    phase=rows.fetch(FIELD,0)
    return :invalid_phase unless phase.is_a?(Integer) && (0..ROLES.length).include?(phase)
    return :already_seen if index<phase
    return :earlier_scene_required unless index==phase
    @inside=true
    begin
      return :pending unless scene.call(index,V.companion(global))==true
      return :state_changed unless A.current_state(global)==rows
      global.instance_variable_set(A::STORE,rows.merge(FIELD=>phase+1).freeze)
      :advanced
    ensure
      @inside=false
    end
  end

  def self.rescued?(global)
    V.fed?(global) && A.current_state(global)[FIELD]==ROLES.length
  end

  def self.show(index,species)
    return false unless GameData::Species.exists?(species)
    name=GameData::Species.get(species).name
    lines=[
      "#{name} parte a rocha e olha para trás, esperando por você.",
      "Um grupo de Houndour cerca a passagem. O rugido de #{name} faz o grupo recuar.",
      "#{name} parte outra rocha, abrindo caminho para a próxima câmara.",
      "Um Houndoom encurrala você! Antes que seu Pokémon consiga atacar, #{name} salta para protegê-lo."
    ]
    pbMessage(lines.fetch(index))
    true
  end

  def self.on_interact(index,id,event)
    outcome=record(global:$PokemonGlobal,map:$game_map,event:event,id:id,index:index,scene:method(:show))
    if outcome==:advanced || outcome==:already_seen
      $game_self_switches[[$game_map.map_id,id,"A"]]=true
      $game_map.need_refresh=true
    end
    outcome
  end
end

# Approved upper Grotto handoff and Nemona's one-time gift, QA only.
module PaldeaOpeningLedge
  G=PaldeaOpeningGrotto
  C=G::V::C
  A=G::A
  F=G::F
  MAP=8028
  NEMONA="Paldea: Nemona at upper grotto ledge [QA]".freeze
  DROP="Paldea: one-way drop to lighthouse road [QA]".freeze
  GIFT="poco_nemona_swift_tm032".freeze
  TM=:TM032
  MOVE=:SWIFT

  def self.complete?(global)
    G.rescued?(global) && A.current_state(global)[GIFT]==true
  end

  def self.consume_rescue(global:,map:,event:,id:,scene:)
    return false unless map && map.map_id==G::MAP && F.owner?(map,event,id,G::ROLES.last)
    return false if complete?(global)
    result=G.record(global:global,map:map,event:event,id:id,index:3,scene:scene)
    [:advanced,:already_seen].include?(result) && G.rescued?(global)
  end

  def self.rescue_exit?(id,event)
    consume_rescue(global:$PokemonGlobal,map:$game_map,event:event,id:id,scene:method(:show_rescue))
  end

  def self.show_rescue(index,species)
    return false unless G.show(index,species)
    name=GameData::Species.get(species).name
    pbMessage("#{name} leva você para fora da gruta. Nemona chama do outro lado da passagem!")
    true
  end

  def self.gift(global:,bag:,map:,event:,id:,item_move:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,NEMONA)
    return :rescue_required unless G.rescued?(global)
    return :already_given if complete?(global)
    return :wrong_item unless item_move.call(TM)==MOVE
    return :bag_full unless bag.can_add?(TM,1)
    previous=bag.quantity(TM)
    pockets=bag.pockets
    copy=Marshal.load(Marshal.dump(pockets))
    begin
      unless bag.add_all(TM,1) && bag.quantity(TM)==previous+1
        pockets.replace(copy)
        return :bag_full
      end
      global.instance_variable_set(A::STORE,A.current_state(global).merge(GIFT=>true).freeze)
    rescue StandardError
      pockets.replace(copy)
      return :delivery_failed
    end
    :given
  end

  def self.on_nemona(id,event)
    result=gift(global:$PokemonGlobal,bag:$bag,map:$game_map,event:event,id:id,
      item_move:->(key) {
        item=GameData::Item.try_get(key)
        item.move if item && item.is_machine?
      })
    case result
    when :given
      pbMessage("Nemona: Que susto! Pegue esta TM032. Ela ensina Swift. Vamos seguir pela trilha até o farol.")
    when :bag_full
      pbMessage("Nemona: Guardei a TM032. Abra espaço na Bolsa e fale comigo de novo.")
    end
    result
  end

  def self.drop_ready?(global,map,event,id)
    map && map.map_id==MAP && F.owner?(map,event,id,DROP) && complete?(global)
  end

  def self.drop?(id,event)
    drop_ready?($PokemonGlobal,$game_map,event,id) &&
      pbMessage("Descer para a trilha do farol?",["Sim","Não"],2)==0
  end
end

# First Arven battle contract. No runtime registration at load or map event yet.
module PaldeaOpeningArven
  L=PaldeaOpeningLedge
  A=L::A
  F=L::F
  V=L::G::V
  # The approved Poco Path exterior owns the scene; not the lighthouse lab.
  MAP=8028
  NAME="Paldea: Arven at lighthouse facade [QA]".freeze
  TYPE=:PALDEA_QA_ARVEN
  SPECIES=:SKWOVET
  ABILITY=:CHEEKPOUCH
  MOVES=[:TACKLE,:TAILWHIP,:BITE].freeze
  LEVEL=5
  PAYOUT=300
  WIN="poco_arven_battle_won".freeze
  BALL="poco_arven_ball_given".freeze
  KEYS={KORAIDON: :PALDEA_KORAIDON_BALL,MIRAIDON: :PALDEA_MIRAIDON_BALL}.freeze

  def self.finished?(global)
    state=A.current_state(global)
    wanted=KEYS[V.companion(global)]
    L.complete?(global) && wanted && state[WIN]==true && state[BALL]==wanted.to_s
  end

  def self.register_native_ball(key)
    species=KEYS.key(key)
    return nil unless species && GameData::Species.exists?(species)
    slot=GameData::Item.get(:BICYCLE).pocket
    if GameData::Item.exists?(key)
      known=GameData::Item.get(key)
      return nil unless known.is_key_item? && known.pocket==slot &&
                        known.has_flag?("PaldeaArvenCompanionBall")
    else
      name=GameData::Species.get(species).name
      GameData::Item.register({
        id:key,real_name:"Poké Bola de #{name}",real_name_plural:"Poké Bolas de #{name}",
        real_description:"A Poké Bola do companheiro de Paldea que Arven confiou a você.",
        pocket:slot,price:0,sell_price:0,consumable:false,flags:["KeyItem","PaldeaArvenCompanionBall"]
      })
    end
    key
  end

  def self.grant(global,bag,key,register)
    return :ball_unavailable unless register.call(key)==key
    return :unexpected_ball if bag.quantity(key)!=0
    return :bag_full unless bag.can_add?(key,1)
    pockets=bag.pockets
    prior=Marshal.load(Marshal.dump(pockets))
    begin
      unless bag.add_all(key,1) && bag.quantity(key)==1
        pockets.replace(prior)
        return :bag_full
      end
      global.instance_variable_set(A::STORE,A.current_state(global).merge(BALL=>key.to_s).freeze)
    rescue StandardError
      pockets.replace(prior)
      return :delivery_failed
    end
    :ball_given
  end

  def self.run(global:,map:,event:,id:,player:,bag:,battle:,register:,recover:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,NAME)
    return :ledge_required unless L.complete?(global)
    return :already_finished if finished?(global)
    return :busy if @inside
    key=KEYS[V.companion(global)]
    return :ball_unavailable unless key
    @inside=true
    begin
      rows=A.current_state(global)
      if rows[WIN]!=true
        outcome=battle.call
        return :state_changed unless A.current_state(global)==rows
        if outcome==2
          recover.call(player)
          return :retry
        end
        return :unfinished unless outcome==1
        money=player.money
        begin
          player.money=money+PAYOUT
          if player.money!=money+PAYOUT
            player.money=money
            return :cash_capacity
          end
          global.instance_variable_set(A::STORE,rows.merge(WIN=>true).freeze)
        rescue StandardError
          player.money=money
          return :payout_failed
        end
      end
      grant(global,bag,key,register)
    ensure
      @inside=false
    end
  end

  def self.native_battle
    return nil if BattleCreationHelperMethods.skip_battle?
    return nil unless GameData::TrainerType.exists?(TYPE) && GameData::Species.exists?(SPECIES) &&
                      GameData::Ability.exists?(ABILITY) &&
                      MOVES.all? { |m| GameData::Move.exists?(m) }
    party=[{species:SPECIES,level:LEVEL,ability:ABILITY,ability_index:0,moves:MOVES.dup,gender:0,no_tera:true}]
    spec=GameData::Trainer.new({id:[TYPE,"Arven",0],trainer_type:TYPE,real_name:"Arven",
                                version:0,items:[],pokemon:party})
    trainer=spec.to_trainer
    # Own this trainer instance only; do not borrow the global donor ability.
    opponent=trainer.party.first
    return nil unless trainer.party.length==1 && opponent.species==SPECIES && opponent.level==LEVEL
    opponent.ability=ABILITY
    return nil unless opponent.ability_id==ABILITY
    setBattleRule("single")
    setBattleRule("canLose")
    setBattleRule("cannotRun")
    setBattleRule("noPartner")
    setBattleRule("noMoney")
    setBattleRule("outcomeVar",0)
    TrainerBattle.start_core(trainer)
  end

  def self.on_interact(id,event)
    result=run(global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$player,bag:$bag,
      battle:method(:native_battle),register:method(:register_native_ball),
      recover:->(player) { player.party.each(&:heal) })
    case result
    when :ball_given
      pbMessage("Arven: Se vai cuidar desse Pokémon, fique com a Poké Bola dele.")
    when :retry
      pbMessage("Arven: Recupere seu time e tente de novo quando estiver pronto.")
    when :bag_full
      pbMessage("Arven: Abra espaço na Bolsa. Guardei a Poké Bola do seu companheiro.")
    end
    result
  end
end

# Arven outside the lighthouse and Nemona above it, on the approved Poco art.
module PaldeaOpeningLighthouse
  R=PaldeaOpeningArven
  F=R::F
  A=R::A
  MAP=R::MAP
  FLAG="PaldeaOpeningArvenQA".freeze
  TOP="Paldea: ladder up to lighthouse lookout [QA]".freeze
  DOWN="Paldea: ladder down from lighthouse lookout [QA]".freeze
  NEMONA="Paldea: Nemona lighthouse lookout [QA]".freeze
  VIEWED="poco_nemona_lighthouse_seen".freeze

  def self.register_arven(types,asset_available)
    return false unless asset_available.call(R::TYPE)
    if types.exists?(R::TYPE)
      old=types.get(R::TYPE)
      return old.real_name=="Rival" && old.gender==0 && old.base_money==60 && old.flags.include?(FLAG)
    end
    types.register({id:R::TYPE,real_name:"Rival",gender:0,base_money:60,skill_level:30,flags:[FLAG]})
    true
  end

  def self.on_arven(id,event)
    return :wrong_owner unless live_owner?($game_map,event,id,R::NAME)
    return :ledge_required unless R::L.complete?($PokemonGlobal)
    return :missing_actor unless register_arven(GameData::TrainerType,->(k) {
      pbResolveBitmap("Graphics/Trainers/#{k}") && pbResolveBitmap("Graphics/Characters/trainer_#{k}")
    })
    unless A.current_state($PokemonGlobal)[R::WIN]==true
      kind=R::V.companion($PokemonGlobal)
      name=GameData::Species.get(kind).name
      pbMessage("Arven: Esse é #{name}. Se quer cuidar dele, mostre o que você consegue fazer numa batalha.")
    end
    R.on_interact(id,event)
  end

  def self.live_owner?(map,event,id,name)
    map && map.map_id==MAP && F.owner?(map,event,id,name)
  end

  def self.climb_ready?(global,map,event,id,name)
    [TOP,DOWN].include?(name) && live_owner?(map,event,id,name) && R.finished?(global)
  end

  def self.climb_up?(id,event)
    climb_ready?($PokemonGlobal,$game_map,event,id,TOP) &&
      pbMessage("Subir ao mirante do farol?",["Sim","Não"],2)==0
  end

  def self.climb_down?(id,event)
    climb_ready?($PokemonGlobal,$game_map,event,id,DOWN) &&
      pbMessage("Descer pela escada?",["Sim","Não"],2)==0
  end

  def self.view(global:,map:,event:,id:,narrate:)
    return :wrong_owner unless live_owner?(map,event,id,NEMONA)
    return :arven_required unless R.finished?(global)
    before=A.current_state(global)
    return :already_viewed if before[VIEWED]==true
    return :pending unless narrate.call==true && A.current_state(global)==before
    global.instance_variable_set(A::STORE,before.merge(VIEWED=>true).freeze)
    :viewed
  end

  def self.viewed?(global)
    R.finished?(global) && A.current_state(global)[VIEWED]==true
  end

  def self.on_nemona(id,event)
    view(global:$PokemonGlobal,map:$game_map,event:event,id:id,narrate:-> {
      pbMessage("Nemona: Olhe para o norte! Lá estão Mesagoza e a Academia.")
      pbMessage("Nemona: Vamos pela Província Sul e paramos em Los Platos primeiro.")
      true
    })
  end
end

module PaldeaOpeningSouthRoad
  L=PaldeaOpeningLighthouse
  F=L::F
  LABELS={8028=>["Paldea: north road after lighthouse [QA]"],
          8012=>["Paldea: south road back to Poco Path [QA]","Paldea: town road to Los Platos [QA]"],
          8001=>["Paldea: Los Platos road to Area One [QA]"]}.transform_values(&:freeze).freeze
  def self.ready?(global,map,event,id)
    return false unless map && LABELS.fetch(map.map_id,[]).any? { |name| F.owner?(map,event,id,name) }
    L.viewed?(global)
  end
  def self.on_gate?(id,event)
    return true if ready?($PokemonGlobal,$game_map,event,id)
    pbMessage("Encontre Nemona no mirante do farol antes de seguir viagem.")
    false
  end
end

# One-time Nemona tutorial and reusable nurse at the approved outdoor Center.
# Wallet/material ledger is for Paldea QA only, not a replacement for other funds.
module PaldeaOpeningLosPlatos
  S=PaldeaOpeningSouthRoad
  A=S::L::A
  F=S::F
  MAP=8001
  NEMONA="Paldea: Nemona introduces the Los Platos Center [QA]".freeze
  NURSE="Paldea: Los Platos nurse [QA]".freeze
  WALLET="paldea_local_lp".freeze
  MATERIALS="paldea_local_materials".freeze
  TUTORIAL="los_platos_center_tutorial".freeze
  INTRO_LP=5000
  STARTER={"MANKEY_FUR"=>10,"RALTS_DUST"=>10,"WOOPER_SLIME"=>10}.freeze

  def self.owner?(map,event,id,name)
    map && map.map_id==MAP && F.owner?(map,event,id,name)
  end

  def self.ready?(global)
    S::L.viewed?(global)
  end

  def self.visited?(global)
    ready?(global) && A.current_state(global)[TUTORIAL]==true
  end

  def self.wallet(rows)
    lp=rows.fetch(WALLET,0)
    material=rows.fetch(MATERIALS,{})
    return nil unless lp.is_a?(Integer) && lp>=0 && material.is_a?(Hash) &&
                      material.all? { |id,count| id.is_a?(String) && count.is_a?(Integer) && count>=0 }
    [lp,material]
  end

  def self.tutorial(global:,map:,event:,id:,explain:)
    return :wrong_owner unless owner?(map,event,id,NEMONA)
    return :lookout_required unless ready?(global)
    return :already_visited if visited?(global)
    return :busy if @introducing
    rows=A.current_state(global)
    purse=wallet(rows)
    return :bad_wallet unless purse
    @introducing=true
    begin
      return :pending unless explain.call==true && A.current_state(global)==rows
      lp,materials=purse
      amounts=materials.merge(STARTER) { |_,before,added| before+added }.freeze
      global.instance_variable_set(A::STORE,rows.merge(TUTORIAL=>true,WALLET=>lp+INTRO_LP,
                                                        MATERIALS=>amounts).freeze)
      :visited
    ensure
      @introducing=false
    end
  end

  def self.heal(global:,map:,event:,id:,player:,confirm:,still_here:)
    return :wrong_owner unless owner?(map,event,id,NURSE)
    return :tutorial_required unless visited?(global)
    return :empty_party unless player && !player.party.empty?
    return :declined unless confirm.call
    return :wrong_owner unless still_here.call && owner?(map,event,id,NURSE)
    player.heal_party
    :healed
  end

  def self.on_nemona(id,event)
    status=tutorial(global:$PokemonGlobal,map:$game_map,event:event,id:id,explain:-> {
      pbMessage("Nemona: Aqui você pode recuperar sua equipe de graça. O balcão azul é a loja e o terminal é a Máquina de MTs.")
      pbMessage("Nemona: Para começar, tome 5.000 LP e alguns materiais para fabricar MTs.")
      true
    })
    status
  end

  def self.on_nurse(id,event)
    map=$game_map
    here=-> { $game_map.equal?(map) && !$game_temp.in_battle && !$game_temp.player_transferring }
    return :wrong_owner unless here.call
    status=heal(global:$PokemonGlobal,map:map,event:event,id:id,player:$player,
                confirm:-> { pbConfirmMessage("Quer que eu cuide dos seus Pokémon?") },still_here:here)
    pbMessage("Sua equipe está recuperada! Volte sempre.") if status==:healed
    status
  end
end

# Second Nemona battle, outside Mesagoza. This module is only loaded for Paldea QA.
module PaldeaOpeningMesagozaGate
  L=PaldeaOpeningLosPlatos
  A=L::A
  F=L::F
  TYPE=PaldeaOpeningBeachBattle::TYPE
  MAP=8012
  NAME="Paldea: Nemona challenges at the Mesagoza gate [QA]".freeze
  LABELS={MAP=>"Paldea: open south gate to Mesagoza [QA]",
          8002=>"Paldea: return from Mesagoza to Area One [QA]"}.freeze
  RESULT="mesagoza_nemona_result".freeze
  GIFT="mesagoza_nemona_revives".freeze
  WIN=540
  LEADS={
    "SPRIGATITO"=>[:QUAXLY,:TORRENT,[:POUND,:GROWL,:WATERGUN,:WORKUP].freeze].freeze,
    "FUECOCO"=>[:SPRIGATITO,:OVERGROW,[:SCRATCH,:TAILWHIP,:LEAFAGE,:BITE].freeze].freeze,
    "QUAXLY"=>[:FUECOCO,:BLAZE,[:TACKLE,:LEER,:EMBER,:ROUND].freeze].freeze,
  }.freeze

  def self.eligible?(global)
    L.visited?(global)
  end

  def self.ready?(global)
    eligible?(global) && %w[win loss].include?(A.current_state(global)[RESULT])
  end

  def self.roster(initial)
    lead=LEADS[initial]
    return nil unless lead
    [[lead[0],8,lead[1],lead[2].dup,nil],[:PAWMI,9,:STATIC,[:THUNDERSHOCK],:ELECTRIC]]
  end

  def self.give(global,bag)
    rows=A.current_state(global)
    return :no_prize unless rows[RESULT]=="win"
    return :already_finished if rows[GIFT]==true
    return :pending_revives unless bag.can_add?(:REVIVE,3)
    previous=bag.quantity(:REVIVE)
    pockets=bag.pockets
    copy=Marshal.load(Marshal.dump(pockets))
    begin
      unless bag.add_all(:REVIVE,3) && bag.quantity(:REVIVE)==previous+3
        pockets.replace(copy)
        return :pending_revives
      end
      global.instance_variable_set(A::STORE,rows.merge(GIFT=>true).freeze)
    rescue StandardError
      pockets.replace(copy)
      return :pending_revives
    end
    :revives_granted
  end

  def self.run(global:,map:,event:,id:,player:,bag:,battle:,heal:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,NAME)
    return :town_required unless eligible?(global)
    return :busy if @handling
    rows=A.current_state(global)
    choices=roster(A::Fact.fact_species(rows))
    return :starter_required unless choices
    @handling=true
    begin
      unless ready?(global)
        decision=battle.call(choices)
        result={1=>"win",2=>"loss"}[decision]
        return :unfinished unless result && A.current_state(global)==rows
        cash=player.money
        begin
          player.money=cash+WIN if result=="win"
          global.instance_variable_set(A::STORE,rows.merge(RESULT=>result).freeze)
        rescue StandardError
          player.money=cash
          return :payout_failed
        end
        heal.call(player) if result=="loss"
        return :lost_continues if result=="loss"
      end
      give(global,bag)
    ensure
      @handling=false
    end
  end

  def self.active?
    @native_active==true
  end

  module PawmiOnly
    def pbRegisterEnemySpecialAction(index)
      result=super
      return result unless PaldeaOpeningMesagozaGate.active? && index.odd?
      actor=@battle.battlers[index]
      if actor && actor.species==:PAWMI && actor.tera_type==:ELECTRIC
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
  end

  module BlockPlayerTera
    def pbCanTerastallize?(index,*args,**kw,&block)
      return false if PaldeaOpeningMesagozaGate.active? && index.even?
      super
    end
  end

  def self.native(choices)
    return nil if BattleCreationHelperMethods.skip_battle?
    return nil unless GameData::TrainerType.exists?(TYPE)
    orb=GameData::Item.try_get(:TERAORB)
    return nil unless orb && orb.has_flag?("TeraOrb") &&
       Battle::AI.method_defined?(:pbRegisterEnemySpecialAction) &&
       Battle.method_defined?(:pbCanTerastallize?)
    party=choices.map do |s,lv,ability,moves,tera|
      return nil unless GameData::Species.exists?(s) && GameData::Ability.exists?(ability) &&
                         moves.all? { |m| GameData::Move.exists?(m) }
      {species:s,level:lv,ability:ability,ability_index:0,moves:moves.dup,gender:0,
       no_tera:tera.nil?,tera_type:tera}
    end
    spec=GameData::Trainer.new({id:[TYPE,"Nemona",1],trainer_type:TYPE,real_name:"Nemona",
                              version:1,items:[:TERAORB],pokemon:party})
    trainer=spec.to_trainer
    return nil unless trainer.party.length==choices.length
    choices.zip(trainer.party).each do |entry,opponent|
      species,level,ability,=entry
      return nil unless opponent.species==species && opponent.level==level
      opponent.ability=ability
      return nil unless opponent.ability_id==ability
    end
    Battle::AI.prepend(PawmiOnly) unless Battle::AI.ancestors.include?(PawmiOnly)
    Battle.prepend(BlockPlayerTera) unless Battle.ancestors.include?(BlockPlayerTera)
    setBattleRule("single")
    setBattleRule("canLose")
    setBattleRule("cannotRun")
    setBattleRule("noPartner")
    setBattleRule("noMoney")
    setBattleRule("outcomeVar",0)
    begin
      @native_active=true
      TrainerBattle.start_core(trainer)
    ensure
      @native_active=false
    end
  end

  def self.on_nemona(id,event)
    state=run(global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$player,bag:$bag,
       battle:method(:native),heal:->(player) { player.heal_party })
    case state
    when :revives_granted
      pbMessage("Nemona: Você venceu meu Pawmi terastalizado! Leve estes três Revives. Pode seguir pelo portão.")
    when :lost_continues
      pbMessage("Nemona: Vamos recuperar seu time. Depois pode seguir para Mesagoza.")
    when :pending_revives
      pbMessage("Nemona: Guardei os Revives para quando você tiver espaço. O portão já está liberado.")
    end
    state
  end

  def self.gate_ready?(global,map,event,id)
    map && F.owner?(map,event,id,LABELS[map.map_id]) && ready?(global)
  end

  def self.on_gate?(id,event)
    return true if gate_ready?($PokemonGlobal,$game_map,event,id)
    pbMessage("Nemona quer falar com você antes de abrir o portão.")
    false
  end
end

# Three bounded passages on the northbound approach, independent of the battle.
module PaldeaOpeningNorthRoad
  L=PaldeaOpeningLosPlatos
  F=L::F
  LABELS={
    8001=>["Paldea: Los Platos north path [QA]"].freeze,
    8012=>["Paldea: return to Los Platos north edge [QA]",
           "Paldea: round the south Center toward the bridge [QA]",
           "Paldea: return around the south Center [QA]"].freeze
  }.freeze

  def self.ready?(global,map,event,id)
    return false unless map && LABELS.fetch(map.map_id,[]).any? { |name| F.owner?(map,event,id,name) }
    L.visited?(global)
  end

  def self.on_road?(id,event)
    return true if ready?($PokemonGlobal,$game_map,event,id)
    pbMessage("Passe primeiro no Centro Pokémon de Los Platos.")
    false
  end

  def self.around_center?(id,event)
    ready?($PokemonGlobal,$game_map,event,id) &&
      pbMessage("Contornar o Centro Pokémon para seguir pela trilha?",["Sim","Não"],2)==0
  end
end

# Mesagoza staircase: Shroodle -> Tera Orb -> Yungoos -> academy admission.
module PaldeaOpeningTeamStar
  G=PaldeaOpeningMesagozaGate
  A=G::A
  F=G::F
  MAP=8002
  NPC=["Paldea: Team Star Shroodle [QA]","Paldea: Nemona offers the Tera Orb [QA]",
       "Paldea: Team Star Yungoos [QA]"].map(&:freeze).freeze
  STEP="mesagoza_team_star_phase".freeze
  ORB=:TERAORB
  TYPES={0=>:PALDEA_QA_STAR_F,2=>:PALDEA_QA_STAR_M}.freeze
  TEAM={
    0=>[:SHROODLE,8,:UNBURDEN,[:SCRATCH,:LEER].freeze,1,416].freeze,
    2=>[:YUNGOOS,9,:STAKEOUT,[:TACKLE,:LEER,:BITE].freeze,0,468].freeze
  }.freeze

  def self.finished?(global)
    G.ready?(global) && A.current_state(global)[STEP]==3
  end

  def self.block_player_tera?
    @active_fight==0
  end

  module NoEarlyOrb
    def pbCanTerastallize?(index,*args,**kw,&block)
      return false if index.even? && PaldeaOpeningTeamStar.block_player_tera?
      super
    end
  end

  def self.gift(global,rows,bag,player,available,charge)
    return :unavailable unless available.call(ORB)
    count=bag.quantity(ORB)
    return :bag_full if count==0 && !bag.can_add?(ORB,1)
    pockets=bag.pockets
    prior=Marshal.load(Marshal.dump(pockets))
    newly_received=count==0
    begin
      if newly_received
        unless bag.add_all(ORB,1) && bag.quantity(ORB)==1
          pockets.replace(prior)
          return :bag_full
        end
      end
      charge.call(player) if newly_received
      global.instance_variable_set(A::STORE,rows.merge(STEP=>2).freeze)
    rescue StandardError
      pockets.replace(prior)
      return :gift_failed
    end
    :orb_ready
  end

  def self.perform(global:,map:,event:,id:,phase:,player:,bag:,battle:,available:,charge:,heal:)
    return :wrong_owner unless map && map.map_id==MAP && phase.is_a?(Integer) && (0..2).cover?(phase) &&
                               F.owner?(map,event,id,NPC[phase])
    return :gate_required unless G.ready?(global)
    rows=A.current_state(global)
    current=rows.fetch(STEP,0)
    return :invalid_progress unless current.is_a?(Integer) && (0..3).cover?(current)
    return :already_finished if phase<current
    return :earlier_phase_required unless phase==current
    return :busy if @working
    @working=true
    begin
      return gift(global,rows,bag,player,available,charge) if phase==1
      data=TEAM.fetch(phase)
      return :orb_required if phase==2 && bag.quantity(ORB)==0
      result=battle.call(phase,data)
      return :state_changed unless A.current_state(global)==rows
      if result==2
        heal.call(player)
        return :retry
      end
      return :unfinished unless result==1
      money=player.money
      begin
        player.money=money+data[-1]
        global.instance_variable_set(A::STORE,rows.merge(STEP=>phase+1).freeze)
      rescue StandardError
        player.money=money
        return :payout_failed
      end
      :won
    ensure
      @working=false
    end
  end

  def self.native(phase,data)
    return nil if BattleCreationHelperMethods.skip_battle?
    type=TYPES.fetch(phase)
    return nil unless GameData::TrainerType.exists?(type)
    species,level,ability,moves,gender,_payment=data
    return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                      moves.all? { |i| GameData::Move.exists?(i) }
    slot=GameData::Species.get(species).abilities.index(ability)||0
    party=[{species:species,level:level,ability:ability,ability_index:slot,moves:moves.dup,gender:gender,no_tera:true}]
    spec=GameData::Trainer.new({id:[type,"Recruta da Equipe Star",0],trainer_type:type,
              real_name:"Recruta da Equipe Star",version:0,items:[],pokemon:party})
    trainer=spec.to_trainer
    foe=trainer.party.first
    return nil unless trainer.party.length==1 && foe.species==species && foe.level==level
    foe.ability=ability
    return nil unless foe.ability_id==ability
    Battle.prepend(NoEarlyOrb) unless Battle.ancestors.include?(NoEarlyOrb)
    setBattleRule("single")
    setBattleRule("canLose")
    setBattleRule("cannotRun")
    setBattleRule("noPartner")
    setBattleRule("noMoney")
    setBattleRule("outcomeVar",0)
    begin
      @active_fight=phase
      TrainerBattle.start_core(trainer)
    ensure
      @active_fight=nil
    end
  end

  def self.on_interact(phase,id,event)
    result=perform(global:$PokemonGlobal,map:$game_map,event:event,id:id,phase:phase,player:$player,bag:$bag,
      battle:method(:native),heal:->(p) { p.heal_party },
      available:->(key) { item=GameData::Item.try_get(key);item && item.has_flag?("TeraOrb") },
      charge:->(p) { p.tera_charged=true })
    case result
    when :orb_ready
      pbMessage("Nemona: Este é seu Tera Orb. Experimente terastalizar na próxima batalha se quiser!")
    when :bag_full
      pbMessage("Nemona: Abra espaço na Bolsa. Vou guardar o Tera Orb para você.")
    when :retry
      pbMessage("Volte a falar com o recruta quando estiver pronto.")
    when :won
      pbMessage("Penny: Obrigada pela ajuda!") if phase==2
    end
    result
  end
end

# Scene actor setup is opt-in and map-local.
module PaldeaOpeningStarField
  S=PaldeaOpeningTeamStar
  A=S::A
  F=S::F
  FLAG="PaldeaStaircaseRecruitQA".freeze
  PENNY="Paldea: Penny before the Academy [QA]".freeze
  def self.active_owner?(map,event,id,phase)
    map && map.map_id==S::MAP && phase.is_a?(Integer) && (0..2).cover?(phase) &&
      F.owner?(map,event,id,S::NPC[phase])
  end
  def self.register(phase,types,art)
    return false unless S::TYPES.key?(phase)
    type=S::TYPES.fetch(phase)
    gender=phase==0 ? 1 : 0
    return false unless art.call(type)
    if types.exists?(type)
      t=types.get(type)
      return t.real_name=="Equipe Star" && t.gender==gender && t.flags.include?(FLAG)
    end
    types.register({id:type,real_name:"Equipe Star",gender:gender,base_money:52,skill_level:26,flags:[FLAG]})
    true
  end
  def self.hide(event_id)
    $game_self_switches[[S::MAP,event_id,"A"]]=true
    $game_map.need_refresh=true
  end
  def self.on_actor(phase,id,event)
    return :wrong_owner unless active_owner?($game_map,event,id,phase)
    state=A.current_state($PokemonGlobal)
    current=state.fetch(S::STEP,0)
    if phase==current && S::G.ready?($PokemonGlobal) && S::TYPES.key?(phase)
      return :missing_actor unless register(phase,GameData::TrainerType,->(t) {
        pbResolveBitmap("Graphics/Trainers/#{t}") && pbResolveBitmap("Graphics/Characters/trainer_#{t}")
      })
      pbMessage(phase==0 ? "Recruta: Ei, não se meta no recrutamento da Equipe Star!" :
                          "Recruta: Agora é a minha vez!")
    end
    result=S.on_interact(phase,id,event)
    if [:won,:orb_ready,:already_finished].include?(result)
      hide(id)
      if S.finished?($PokemonGlobal)
        $game_map.events.each { |eid,row| hide(eid) if row.name==PENNY }
      end
    end
    result
  end
  def self.on_penny(id,event)
    return false unless $game_map && $game_map.map_id==S::MAP && F.owner?($game_map,event,id,PENNY)
    if S.finished?($PokemonGlobal)
      hide(id)
    else
      pbMessage("Penny: Eu já disse que não quero entrar na Equipe Star...")
    end
    true
  end
  def self.stair?(id,event,facing)
    labels={up:"Paldea: stairs toward the Academy [QA]",down:"Paldea: stairs back to Mesagoza plaza [QA]"}
    return false unless $game_map && $game_map.map_id==S::MAP &&
                        F.owner?($game_map,event,id,labels[facing])
    return true if S.finished?($PokemonGlobal)
    pbMessage("A Equipe Star ainda está bloqueando as escadas.")
    false
  end
end

module PaldeaOpeningAcademy
  S=PaldeaOpeningTeamStar
  A=S::A
  F=S::F
  MAP=8031
  DOORS={8002=>"Paldea: front door of the Academy [QA]",
         8031=>"Paldea: return to the Academy stairway [QA]"}.freeze
  LOBBY="Paldea: Nemona welcomes you to the Academy [QA]".freeze
  WELCOME="paldea_academy_welcome".freeze
  COVE=PaldeaOpeningCove
  EDITIONS={KORAIDON:"Naranja",MIRAIDON:"Uva"}.freeze

  def self.door_ready?(global,map,event,id)
    map && F.owner?(map,event,id,DOORS[map.map_id]) && S.finished?(global)
  end

  def self.on_door?(id,event)
    return true if door_ready?($PokemonGlobal,$game_map,event,id)
    pbMessage("Conclua a cena da Equipe Star antes de entrar na Academia.")
    false
  end

  def self.edition(global)
    EDITIONS[COVE.companion(global)]
  end

  def self.welcomed?(global)
    S.finished?(global) && A.current_state(global)[WELCOME]==true
  end

  def self.welcome(global:,map:,event:,id:,say:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,LOBBY)
    return :star_required unless S.finished?(global)
    return :already_welcomed if welcomed?(global)
    school=edition(global)
    return :missing_edition unless school
    rows=A.current_state(global)
    return :pending unless say.call(school)==true && A.current_state(global)==rows
    global.instance_variable_set(A::STORE,rows.merge(WELCOME=>true).freeze)
    :welcomed
  end

  def self.on_nemona(id,event)
    welcome(global:$PokemonGlobal,map:$game_map,event:event,id:id,say:->(school) {
      pbMessage("Nemona: Bem-vindo à Academia #{school}! Aqui no saguão você pode se inscrever para as aulas.")
      pbMessage("Nemona: Vou contar ao diretor Clavell o que aconteceu com a Equipe Star e com a Penny. A turma 1-A vai começar.")
      true
    })
  end
end

# Academy conversations, using the actual story dependencies, not map activation.
module PaldeaAcademyOrientation
  H=PaldeaOpeningAcademy
  A=H::A
  F=H::F
  MAP=8031
  STATE="paldea_academy_orientation".freeze
  SCENES={
    homeroom:"Paldea: Jacq first homeroom [QA]",
    staff:"Paldea: Nemona and La Primera in the staff room [QA]",
    cafeteria:"Paldea: Arven and Cassiopeia in the cafeteria [QA]",
    director:"Paldea: professor briefing in Clavell office [QA]",
    dorm:"Paldea: first night in the Academy dorm [QA]",
  }.freeze
  PRE={homeroom:[],staff:[:homeroom],cafeteria:[:homeroom],director:[:staff,:cafeteria],dorm:[:director]}.freeze

  def self.current(global)
    h=A.current_state(global).fetch(STATE,{})
    raise ArgumentError,"Unknown academy orientation state" unless h.is_a?(Hash) &&
        h.keys.all? { |k| SCENES.key?(k) } && h.values.all? { |v| v==true }
    h
  end

  def self.eligible?(global,phase)
    return false unless H.welcomed?(global) && PRE.key?(phase)
    prior=current(global)
    PRE.fetch(phase).all? { |r| prior[r]==true }
  end

  def self.rested?(global)
    eligible?(global,:dorm) && current(global)[:dorm]==true
  end

  def self.record(global:,map:,event:,id:,phase:,present:,reward:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,SCENES[phase])
    return :earlier_scene_required unless eligible?(global,phase)
    now=current(global)
    return :already_seen if now[phase]==true
    return :busy if @locked
    school=H.edition(global)
    return :missing_edition unless school
    @locked=true
    begin
      prior=A.current_state(global)
      return :postponed unless present.call(phase,school)==true && A.current_state(global)==prior
      return :reward_pending unless reward.call(phase)==true
      global.instance_variable_set(A::STORE,prior.merge(STATE=>now.merge(phase=>true).freeze).freeze)
      :recorded
    ensure
      @locked=false
    end
  end

  def self.stardust(bag)
    return false unless bag.can_add?(:STARDUST,1)
    before=bag.quantity(:STARDUST)
    pockets=bag.pockets
    snap=Marshal.load(Marshal.dump(pockets))
    begin
      return true if bag.add_all(:STARDUST,1) && bag.quantity(:STARDUST)==before+1
    rescue StandardError
      # Restore the approved pre-mutation inventory below.
    end
    pockets.replace(snap)
    false
  end

  def self.present(phase,school)
    case phase
    when :homeroom
      pbMessage("Jacq: Boas-vindas à turma 1-A! Sou o professor de Biologia. Pode se sentar na segunda fileira.")
    when :staff
      pbMessage("Nemona: Aquela era Geeta, La Primera! Quero que você desafie os oito ginásios e tente alcançar o nível de Campeão.")
    when :cafeteria
      unless $bag.can_add?(:STARDUST,1)
        pbMessage("Arven: Abra espaço na Bolsa para eu poder entregar o presente.")
        return false
      end
      pbMessage("Arven: Preciso de ajuda com os cinco Titãs. As Herba Mystica que eles guardam têm propriedades especiais.")
      pbMessage("Arven: Leve esta Poeira Estelar. Obrigado por me ouvir.")
      pbMessage("Seu Rotom Phone toca. Cassiopeia pede sua ajuda com a Operação Starfall.")
    when :director
      who=school=="Naranja" ? "Sada" : "Turo"
      partner=school=="Naranja" ? "Koraidon" : "Miraidon"
      pbMessage("Clavell: Alguém da Área Zero quer falar com você.")
      pbMessage("#{who}: Conheço #{partner}. Ele precisa recuperar as forças. Posso confiar os cuidados dele a você?")
    when :dorm
      return false unless pbMessage("Descansar na cama do dormitório?",["Sim","Não"],2)==0
      pbMessage("Alguns dias se passam. Um anúncio pede que os alunos se reúnam no pátio.")
    end
    true
  end

  def self.on_room(phase,id,event)
    record(global:$PokemonGlobal,map:$game_map,event:event,id:id,phase:phase,present:method(:present),
      reward:->(kind) {
        case kind
        when :cafeteria then stardust($bag)
        when :dorm then $player.heal_party; true
        else true
        end
      })
  end
end

# Local Academy itinerary. No save data is written by the travel desk.
module PaldeaAcademyTravel
  O=PaldeaAcademyOrientation
  MAP=O::MAP
  DESK="Paldea: Academy travel terminal [QA]".freeze
  FRONT=[21,10].freeze
  NAMES={
    homeroom:"Sala 1-A",staff:"Sala dos professores",cafeteria:"Cantina",
    director:"Gabinete do diretor",dorm:"Dormitório"
  }.freeze
  LANDINGS={
    homeroom:[56,16].freeze,staff:[77,40].freeze,cafeteria:[88,17].freeze,
    director:[16,42].freeze,dorm:[47,38].freeze
  }.freeze
  def self.label(phase)
    NAMES.key?(phase) ? "Paldea: Academy return from #{phase} [QA]" : nil
  end

  def self.at?(player,xy)
    player && xy && player.x==xy[0] && player.y==xy[1]
  end

  def self.options(global)
    NAMES.keys.select { |phase| O.eligible?(global,phase) }
  end

  def self.choose(global:,map:,event:,id:,player:,pick:)
    return nil unless map && map.map_id==MAP && O::F.owner?(map,event,id,DESK) && at?(player,FRONT)
    list=options(global)
    return nil if list.empty?
    pos=pick.call(list.map { |phase| NAMES.fetch(phase) }+["Voltar"])
    return nil unless pos.is_a?(Integer) && pos>=0 && pos<list.length
    phase=list[pos]
    O.eligible?(global,phase) ? phase : nil
  end

  def self.can_return?(map,event,id,player,phase)
    map && map.map_id==MAP && O::F.owner?(map,event,id,label(phase)) && at?(player,LANDINGS[phase])
  end

  def self.on_choose(id,event)
    choose(global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$game_player,
      pick:->(entries) { pbMessage("Selecione uma sala da Academia.",entries,entries.length) })
  end

  def self.on_return?(id,event,phase)
    can_return?($game_map,event,id,$game_player,phase)
  end
end

# Story opening only: the announcement and the three invitations are separate.
module PaldeaTreasureHunt
  T=PaldeaAcademyTravel
  O=T::O
  A=O::A
  F=O::F
  CITY=8002
  STATE="paldea_treasure_briefing".freeze
  YARD="Paldea: Clavell announces the Treasure Hunt [QA]".freeze
  EXIT="Paldea: return from the Academy schoolyard [QA]".freeze
  OUTSIDE=["Paldea: Nemona at the start of the Treasure Hunt [QA]",
           "Paldea: Arven at the start of the Treasure Hunt [QA]"].freeze
  ARCS=[:victory_road,:path_of_legends,:starfall_street].freeze
  STAGES=[:announcement,:invitations].freeze

  def self.stage(global)
    a=A.current_state(global)[STATE]
    raise ArgumentError,"Invalid Treasure Hunt state" unless a.nil? || STAGES.include?(a)
    a
  end

  def self.announced?(global)
    O.rested?(global) && STAGES.include?(stage(global))
  end

  def self.briefed?(global)
    announced?(global) && stage(global)==:invitations
  end

  def self.record(global:,map:,event:,id:,kind:,present:)
    labels=kind==:announcement ? [YARD] : (kind==:invitations ? OUTSIDE : [])
    return :wrong_owner unless map && map.map_id==CITY && labels.any? { |label| F.owner?(map,event,id,label) }
    return :rest_required unless O.rested?(global)
    prior=A.current_state(global)
    now=stage(global)
    case kind
    when :announcement
      return :already_seen if now
    when :invitations
      return :announcement_required if now.nil?
      return :already_seen if now==kind
    end
    return :busy if @running
    @running=true
    begin
      edition=O::H.edition(global)
      return :missing_edition unless edition
      return :postponed unless present.call(kind,edition)==true && A.current_state(global)==prior
      global.instance_variable_set(A::STORE,prior.merge(STATE=>kind).freeze)
      :recorded
    ensure
      @running=false
    end
  end

  def self.pick_room_or_yard(global:,map:,event:,id:,player:,pick:)
    return nil unless map && map.map_id==T::MAP && F.owner?(map,event,id,T::DESK) && T.at?(player,T::FRONT)
    options=T.options(global)
    if O.rested?(global)
      options=options+[:schoolyard]
    end
    return nil if options.empty?
    labels=options.map { |k| k==:schoolyard ? "Pátio da Academia" : T::NAMES.fetch(k) }
    pos=pick.call(labels+["Voltar"])
    return nil unless pos.is_a?(Integer) && pos>=0 && pos<options.length
    choice=options[pos]
    if choice==:schoolyard
      O.rested?(global) ? choice : nil
    else
      O.eligible?(global,choice) ? choice : nil
    end
  end

  def self.exit?(map,event,id,player)
    map && map.map_id==CITY && F.owner?(map,event,id,EXIT) && T.at?(player,[59,27])
  end

  def self.on_choose(id,event)
    pick_room_or_yard(global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$game_player,
      pick:->(choices) { pbMessage("Selecione um destino da Academia.",choices,choices.length) })
  end

  def self.on_exit?(id,event,to_steps)
    exit?($game_map,event,id,$game_player) && announced?($PokemonGlobal)==to_steps
  end

  def self.present(kind,edition)
    partner=edition=="Naranja" ? "Koraidon" : "Miraidon"
    if kind==:announcement
      pbMessage("Clavell: Começa hoje o projeto de campo da Academia #{edition}: a Caça ao Tesouro!")
      pbMessage("Clavell: Viajem por Paldea e descubram o que é valioso para vocês. Não entrem na Grande Cratera.")
    else
      pbMessage("Nemona: Na Rota da Vitória, desafie os oito ginásios e depois tente alcançar o nível de Campeão.")
      pbMessage("Arven: No Caminho das Lendas, procure comigo os cinco Titãs e as Herba Mystica.")
      pbMessage("Cassiopeia liga: Na Operação Starfall, ajude a desmantelar as cinco bases da Equipe Star.")
      pbMessage("Arven: E quando encontrarmos as ervas, vou fazer um sanduíche que até #{partner} vai querer provar.")
    end
    true
  end

  def self.on_scene(id,event,kind)
    result=record(global:$PokemonGlobal,map:$game_map,event:event,id:id,kind:kind,present:method(:present))
    case result
    when :rest_required then pbMessage("A atividade começa depois de descansar no dormitório.")
    when :announcement_required then pbMessage("Clavell espera os alunos no pátio. Use o terminal do saguão.")
    else nil
    end
  end
end

# Provincial travel follows the public roads only after the Academy briefing.
module PaldeaProvincialTravel
  H=PaldeaTreasureHunt
  GATES={
    west: [8002,[1,50],"Paldea: west road from Mesagoza [QA]"],
    east: [8002,[98,46],"Paldea: east road from Mesagoza [QA]"],
    west_return: [8013,[64,30],"Paldea: return from South Province Area Two [QA]"],
    east_return: [8014,[3,25],"Paldea: return from South Province Area Three [QA]"],
    cortondo: [8013,[5,13],"Paldea: road to Cortondo [QA]"],
    cortondo_return: [8003,[67,26],"Paldea: road back from Cortondo [QA]"],
  }.freeze

  def self.eligible?(global,map,event,id,player,key)
    row=GATES[key]
    return false unless row && map && map.map_id==row[0] &&
      H::F.owner?(map,event,id,row[2]) && H::T.at?(player,row[1])
    H.briefed?(global)
  end

  def self.on_gate?(id,event,key)
    return true if eligible?($PokemonGlobal,$game_map,event,id,$game_player,key)
    row=GATES[key]
    if row && $game_map && $game_map.map_id==row[0] && H::F.owner?($game_map,event,id,row[2])
      pbMessage("Conclua a apresentação da Caça ao Tesouro na Academia antes de seguir.")
    end
    false
  end
end

# Cortondo-only event policy for the reviewed court, not a route or badge unlock.
module PaldeaCortondoOlive
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  MAP=8003
  KEY="paldea.cortondo.olive.v1".freeze
  TABLE={"desk"=>"Paldea: Cortondo registration [QA]",
         "attendant"=>"Paldea: Cortondo course attendant [QA]",
         "olive"=>"Paldea: Cortondo movable olive [QA]"}.freeze
  START=[41,13].freeze
  GOAL=[53,14].freeze
  D={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze

  def self.in_court?(xy)
    xy.is_a?(Array) && xy.length==2 && xy.all? { |v| v.is_a?(Integer) } &&
      (39..53).cover?(xy[0]) && (9..14).cover?(xy[1])
  end

  def self.pos(event)
    [event.x,event.y]
  end

  def self.owner?(map,event,id,kind)
    map && map.map_id==MAP && F.owner?(map,event,id,TABLE.fetch(kind))
  end

  def self.state(global)
    s=A.current_state(global)[KEY]
    return nil if s.nil?
    valid=s.is_a?(Hash) && s.keys.sort==%w[phase xy] &&
      (s["phase"]=="registered" && s["xy"].nil? ||
       s["phase"]=="active" && in_court?(s["xy"]) && s["xy"]!=GOAL ||
       s["phase"]=="passed" && s["xy"]==GOAL)
    raise ArgumentError,"Unrecognized Cortondo trial save" unless valid
    s
  end

  def self.write(global,phase,xy)
    s={"phase"=>phase.freeze,"xy"=>xy && xy.dup.freeze}.freeze
    global.instance_variable_set(A::STORE,A.current_state(global).merge(KEY=>s).freeze)
  end

  def self.event_is_adjacent?(hero,event)
    dx,dy=D.fetch(hero.direction,[0,0])
    (dx!=0 || dy!=0) && [hero.x+dx,hero.y+dy]==pos(event)
  end

  def self.register(global:,map:,event:,id:,player:)
    return :wrong_owner unless owner?(map,event,id,"desk") && event_is_adjacent?(player,event)
    return :briefing_required unless H.briefed?(global)
    return :already_registered if state(global)
    write(global,"registered",nil)
    :registered
  end

  # Only a later native map binder can place the event; this routine never
  # grants a badge or opens a door. Returning to the course can resume position.
  def self.begin_or_resume(global:,map:,event:,id:,player:)
    return :wrong_owner unless owner?(map,event,id,"attendant") && event_is_adjacent?(player,event)
    return :briefing_required unless H.briefed?(global)
    prior=state(global)
    return :desk_required unless prior
    return :finished if prior["phase"]=="passed"
    return :resume if prior["phase"]=="active"
    write(global,"active",START)
    :started
  end

  # The caller supplies the native single-step movement operation. Only a
  # witnessed one-square displacement with intact ownership can advance state.
  def self.push(global:,map:,event:,id:,player:,legal:,step:)
    return :wrong_owner unless owner?(map,event,id,"olive") && event_is_adjacent?(player,event) && in_court?(pos(player))
    return :briefing_required unless H.briefed?(global)
    current=state(global)
    return :not_active unless current && current["phase"]=="active"
    return :stale_position unless pos(event)==current["xy"]
    return :busy if @pushing
    d=player.direction
    dx,dy=D.fetch(d)
    xy=[event.x+dx,event.y+dy]
    return :blocked unless in_court?(xy) && legal.call(event,d,xy)
    @pushing=true
    begin
      step.call(event,d)
      return :blocked if pos(event)==current["xy"]
      raise "Olive moved incorrectly" unless pos(event)==xy && state(global)==current &&
                                            owner?(map,event,id,"olive")
      done=xy==GOAL
      write(global,done ? "passed" : "active",xy)
      done ? :passed : :pushed
    ensure
      @pushing=false
    end
  end

  def self.passed?(global)
    H.briefed?(global) && state(global)&.fetch("phase")=="passed"
  end
end

# Native adapter for the Cortondo court; no badge or Leader state belongs here.
module PaldeaCortondoTrial
  O=PaldeaCortondoOlive
  MAP=O::MAP
  FIELD_OUT=[47,16].freeze
  FIELD_IN=[47,14].freeze
  RECEPTION_IN=[90,19].freeze
  RECEPTION_OUT=[40,25].freeze
  DOORS={inside:"Paldea: Cortondo reception entrance [QA]",
         outside:"Paldea: Cortondo reception exit [QA]"}.freeze
  MOVES={2=>:move_down,4=>:move_left,6=>:move_right,8=>:move_up}.freeze
  def self.door?(id,event,to)
    $game_map&.map_id==MAP && O::F.owner?($game_map,event,id,DOORS.fetch(to)) &&
      O.event_is_adjacent?($game_player,event) &&
      O.pos($game_player)==(to==:inside ? RECEPTION_OUT : RECEPTION_IN)
  end

  def self.context(id,event)
    {global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$game_player}
  end

  def self.desk(id,event)
    result=O.register(**context(id,event))
    case result
    when :registered
      pbMessage("Recepção: Inscrição feita! Vá ao campo e empurre a azeitona até a cesta.")
    when :briefing_required
      pbMessage("Recepção: Conclua a apresentação da Caça ao Tesouro primeiro.")
    when :already_registered
      if O.passed?($PokemonGlobal)
        pbMessage("Recepção: Você concluiu o Desafio da Azeitona!")
      else
        pbMessage("Recepção: Sua inscrição está feita. O campo fica do lado de fora.")
      end
    end
  end

  def self.field(id,event,to)
    return false unless O.owner?($game_map,event,id,"attendant") && O.event_is_adjacent?($game_player,event)
    if to==:outside
      return O.pos($game_player)==FIELD_IN
    end
    return false unless to==:inside && O.pos($game_player)==FIELD_OUT
    result=O.begin_or_resume(**context(id,event))
    case result
    when :desk_required,:briefing_required
      pbMessage("Procure a recepção do ginásio para se inscrever primeiro.")
      false
    when :started
      pbMessage("Empurre a azeitona até a cesta. Você pode contorná-la se precisar mudar a direção.")
      true
    when :resume,:finished
      true
    else false
    end
  end

  def self.push(id,event)
    result=O.push(**context(id,event),
      legal:->(obj,d,_target) { !obj.moving? && !obj.through && obj.can_move_in_direction?(d,true) },
      step:->(obj,d) { obj.public_send(MOVES.fetch(d)) })
    pbMessage("Você concluiu o Desafio da Azeitona!") if result==:passed
    result
  end

  # The baked artwork is never rewritten. Cover just its static olive pixels
  # in the disposable renderer and display the native character in their place.
  module Raster
    def initialize(*args,&block)
      super
      return unless @map.map_id==MAP && @paldea_approved_chunks
      olive=@map.events.values.find { |e| e.name==O::TABLE.fetch("olive") }
      return unless olive && O.owner?(@map,olive,olive.id,"olive")
      target=O.state($PokemonGlobal)&.fetch("xy") || O::START
      olive.moveto(*target) if O.pos(olive)!=target
      rect=Rect.new(0,0,64,64)
      patch=Bitmap.new("Graphics/Pictures/PaldeaQACortondoOliveMask.png")
      begin
        offsets=[40*32,13*32]
        matches=@paldea_approved_chunks.select do |sprite,x,y|
          offsets[0]>=x && offsets[1]>=y && offsets[0]+64<=x+sprite.bitmap.width &&
            offsets[1]+64<=y+sprite.bitmap.height
        end
        raise "Olive mask does not fit the original raster page" unless matches.length==1
        sprite,x,y=matches.first
        sprite.bitmap.blt(offsets[0]-x,offsets[1]-y,patch,rect)
      ensure
        patch.dispose
      end
    end
  end
end

# Android intake: install raster hooks only after native plugins have finished loading.

# Katy's proof is regional and separate from native global badge indexes.
module PaldeaCortondoKaty
  O=PaldeaCortondoOlive
  A=O::A
  F=O::F
  MAP=8003
  NAME="Paldea: Katy at the Cortondo battle court [QA]".freeze
  WON="paldea.cortondo.katy.won.v1".freeze
  TM="paldea.cortondo.katy.pounce.v1".freeze
  TRAINER=:PALDEA_QA_KATY
  ITEM=:TM021
  WIN=2700
  TEAM=[
    [:NYMBLE,14,:SWARM,[:STRUGGLEBUG,:DOUBLEKICK].freeze,0,nil].freeze,
    [:TAROUNTULA,14,:INSOMNIA,[:BUGBITE,:ASSURANCE].freeze,1,nil].freeze,
    [:TEDDIURSA,15,:PICKUP,[:FURYCUTTER,:FURYSWIPES].freeze,1,:BUG].freeze,
  ].freeze

  def self.badge?(global)
    O.passed?(global) && A.current_state(global)[WON]==true
  end

  def self.reward(global,bag,compatible)
    return :no_badge unless badge?(global)
    rows=A.current_state(global)
    return :already_claimed if rows[TM]
    return :tm_unavailable unless compatible.call
    return :tm_pending unless bag.can_add?(ITEM,1)
    prior=bag.quantity(ITEM)
    pockets=bag.pockets
    snapshot=Marshal.load(Marshal.dump(pockets))
    begin
      unless bag.add_all(ITEM,1) && bag.quantity(ITEM)==prior+1
        pockets.replace(snapshot)
        return :tm_pending
      end
      global.instance_variable_set(A::STORE,rows.merge(TM=>true).freeze)
    rescue StandardError
      pockets.replace(snapshot)
      return :tm_pending
    end
    :tm_granted
  end

  def self.challenge(global:,map:,event:,id:,player:,hero:,bag:,battle:,heal:,compatible:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,NAME) &&
                               O.event_is_adjacent?(hero,event)
    return :trial_required unless O.passed?(global)
    return :busy if @engaged
    @engaged=true
    begin
      unless badge?(global)
        before=A.current_state(global)
        result=battle.call(TEAM)
        return :unfinished unless A.current_state(global)==before
        if result==2
          heal.call(player)
          return :lost_retry
        end
        return :unfinished unless result==1
        cash=player.money
        begin
          player.money=cash+WIN
          global.instance_variable_set(A::STORE,before.merge(WON=>true).freeze)
        rescue StandardError
          player.money=cash
          return :payout_failed
        end
      end
      reward(global,bag,compatible)
    ensure
      @engaged=false
    end
  end

  def self.native_active?
    @native_active==true
  end

  module FinalTeraOnly
    def pbRegisterEnemySpecialAction(index)
      result=super
      return result unless PaldeaCortondoKaty.native_active? && index.odd?
      actor=@battle.battlers[index]
      if actor && actor.species==:TEDDIURSA && actor.tera_type==:BUG
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
  end

  def self.native(team)
    return nil if BattleCreationHelperMethods.skip_battle?
    return nil unless GameData::TrainerType.exists?(TRAINER) && GameData::Item.exists?(:TERAORB) &&
       Battle::AI.method_defined?(:pbRegisterEnemySpecialAction) && Battle.method_defined?(:pbCanTerastallize?)
    party=team.map do |species,level,ability,moves,gender,tera|
      return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                        moves.all? { |m| GameData::Move.exists?(m) }
      {species:species,level:level,ability:ability,ability_index:0,moves:moves.dup,gender:gender,
       no_tera:tera.nil?,tera_type:tera}
    end
    spec=GameData::Trainer.new({id:[TRAINER,"Katy",0],trainer_type:TRAINER,real_name:"Katy",version:0,
                               items:[:TERAORB],pokemon:party})
    trainer=spec.to_trainer
    return nil unless trainer.party.length==team.length
    team.zip(trainer.party).each do |entry,foe|
      species,level,ability,=entry
      return nil unless foe.species==species && foe.level==level
      foe.ability=ability
      return nil unless foe.ability_id==ability
    end
    Battle::AI.prepend(FinalTeraOnly) unless Battle::AI.ancestors.include?(FinalTeraOnly)
    %w[single canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
    setBattleRule("outcomeVar",0)
    begin
      @native_active=true
      TrainerBattle.start_core(trainer)
    ensure
      @native_active=false
    end
  end

  def self.tm_compatible?
    item=GameData::Item.try_get(ITEM)
    item && item.move==:POUNCE
  end
end

# The visible Cortondo court remains gated by the physical Olive Roll result.
module PaldeaKatyCourt
  K=PaldeaCortondoKaty
  T=PaldeaCortondoTrial
  O=T::O
  ENTRY="Paldea: Cortondo battle escort [QA]".freeze
  EXIT="Paldea: return to Cortondo reception [QA]".freeze

  def self.owned?(id,event,label,xy)
    $game_map&.map_id==O::MAP && O::F.owner?($game_map,event,id,label) &&
      O.event_is_adjacent?($game_player,event) && O.pos($game_player)==xy
  end

  def self.enter?(id,event)
    return false unless owned?(id,event,ENTRY,[94,10])
    return true if O.passed?($PokemonGlobal)
    pbMessage("Recepção: Termine o Desafio da Azeitona antes de enfrentar a Katy.")
    false
  end

  def self.leave?(id,event)
    owned?(id,event,EXIT,[34,18])
  end

  def self.register
    flag="PaldeaCortondoKatyQA"
    if GameData::TrainerType.exists?(K::TRAINER)
      type=GameData::TrainerType.get(K::TRAINER)
      return type.real_name=="Líder de Ginásio" && type.flags.include?(flag)
    end
    return false unless pbResolveBitmap("Graphics/Trainers/#{K::TRAINER}") &&
                        pbResolveBitmap("Graphics/Characters/trainer_#{K::TRAINER}")
    GameData::TrainerType.register({id:K::TRAINER,real_name:"Líder de Ginásio",gender:1,
                                  base_money:180,skill_level:100,flags:[flag]})
    true
  end

  def self.match?(id,event)
    return false unless owned?(id,event,K::NAME,[36,18]) && register
    already=K.badge?($PokemonGlobal)
    result=K.challenge(**T.context(id,event).merge(player:$player,hero:$game_player,bag:$bag,
         battle:K.method(:native),heal:->(p) { p.heal_party },compatible:K.method(:tm_compatible?)))
    pbMessage("Katy: A Insígnia do Inseto é sua!") if !already && K.badge?($PokemonGlobal)
    case result
    when :tm_granted
      pbMessage("Katy: Leve a MT021, Pounce. Até a próxima!")
    when :tm_pending
      pbMessage("Katy: Sua insígnia está registrada. Volte quando tiver espaço na Bolsa para a MT021.")
    when :tm_unavailable
      pbMessage("Katy: A insígnia está registrada. A MT ainda não está disponível nesta versão.")
    when :lost_retry
      pbMessage("Katy: Vamos recuperar sua equipe. Você pode tentar de novo quando quiser.")
    end
    K.badge?($PokemonGlobal)
  end
end
