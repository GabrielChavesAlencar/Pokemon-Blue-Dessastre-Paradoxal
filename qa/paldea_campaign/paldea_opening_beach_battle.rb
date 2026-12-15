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
