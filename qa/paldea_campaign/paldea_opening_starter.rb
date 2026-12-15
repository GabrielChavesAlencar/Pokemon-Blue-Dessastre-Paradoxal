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
