module PaldeaAreaZeroPhysical
  G = PaldeaAreaZeroStoryGate
  A = G::A
  GATES = { entry: 8050, descent: 8050, gate_exit: 8050, lab_in: 8051, gate_out: 8051, lab_out: 8056 }.freeze
  STATION_MAPS = (8052..8055).freeze
  KINDS = %i[portal station_in station_out station_terminal].freeze

  def self.bind!(rows)
    raise ArgumentError, "Area Zero binding already mounted" if @bindings
    slots = {}
    rows.each do |r|
      key, map, id, name, x, y, kind, number = r
      raise ArgumentError, "Invalid Area Zero event identity" unless key.is_a?(Symbol) && !slots.key?(key) &&
        [id, x, y].all? { |n| n.is_a?(Integer) && n >= 0 } && id > 0 &&
        name.is_a?(String) && name.start_with?("Paldea: Area Zero ") && KINDS.include?(kind)
      valid = case kind
              when :portal
                GATES[key] == map && number.nil?
              when :station_in
                map == 8051 && number.is_a?(Integer) && number.between?(1,4)
              when :station_out, :station_terminal
                number.is_a?(Integer) && number.between?(1,4) && map == STATION_MAPS.begin + number - 1
              end
      raise ArgumentError, "Unexpected Area Zero map owner" unless valid
      raise ArgumentError, "Duplicate Area Zero event" if slots.values.any? { |o| o[0,2] == [map,id] || o[0] == map && o[3,2] == [x,y] }
      slots[key] = [map, id, name.dup.freeze, x, y, kind, number].freeze
    end
    KINDS.drop(1).each do |kind|
      ns = slots.values.select { |slot| slot[5] == kind }.map(&:last).sort
      raise ArgumentError, "Missing or duplicated research station" unless ns == [1,2,3,4]
    end
    raise ArgumentError, "Missing Area Zero gate" unless (GATES.keys - slots.keys).empty?
    @bindings = slots.freeze
  end

  def self.owned(key, id, event, map, player)
    return nil unless @bindings && map && event && player
    row = @bindings[key]
    return nil unless row
    map_id, native_id, name, x, y, = row
    return nil unless map.map_id == map_id && native_id == id &&
      map.events[id].equal?(event) && event.name == name && event.x == x && event.y == y
    return nil unless (player.x - x).abs + (player.y - y).abs <= 1
    row
  end

  def self.allowed?(key, row, global)
    return false unless row && global
    case row[5]
    when :station_in
      return G.station_allowed?(global, row[6])
    when :station_out
      return true  # An incomplete cleared flag must never strand the player.
    when :portal
      return true if [:gate_exit, :gate_out, :lab_out].include?(key)
      return G.lab_allowed?(global) if key == :lab_in
      return G.available?(global)
    end
    false
  end

  def self.portal?(key, id, event)
    row = owned(key, id, event, $game_map, $game_player)
    return false unless row
    return true if allowed?(key, row, $PokemonGlobal)
    case key
    when :entry, :descent
      pbMessage("Conclua os três caminhos da Caça ao Tesouro antes de descer.")
    when :lab_in
      pbMessage("O laboratório continua selado. Consulte os painéis das quatro estações.")
    else
      pbMessage("A estação anterior precisa estar registrada no seu comunicador.")
    end
    false
  end

  def self.record_station(key, id, event, map, player, global)
    row = owned(key, id, event, map, player)
    return :wrong_panel unless row && row[5] == :station_terminal
    station = row[6]
    return :locked unless global && G.station_allowed?(global, station)
    state = A.current_state(global)
    flag = G::STATIONS.fetch(station - 1)
    return :already_recorded if state[flag] == true
    global.instance_variable_set(A::STORE, state.merge(flag => true).freeze)
    :recorded
  end

  def self.panel(key, id, event)
    status = record_station(key, id, event, $game_map, $game_player, $PokemonGlobal)
    case status
    when :recorded
      pbMessage("O painel aceita a senha. A trava desta estação foi desativada.")
    when :already_recorded
      pbMessage("Este painel já está registrado.")
    when :locked
      pbMessage("O painel ainda está bloqueado.")
    end
    status
  end
end

PaldeaAreaZeroPhysical.bind!([
[:entry,8050,1,"Paldea: Area Zero entry [QA]",32,33,:portal,nil],
[:gate_exit,8050,2,"Paldea: Area Zero gate_exit [QA]",86,23,:portal,nil],
[:descent,8050,3,"Paldea: Area Zero descent [QA]",86,22,:portal,nil],
[:gate_out,8051,1,"Paldea: Area Zero gate_out [QA]",51,57,:portal,nil],
[:lab_in,8051,2,"Paldea: Area Zero lab_in [QA]",50,56,:portal,nil],
[:lab_out,8056,1,"Paldea: Area Zero lab_out [QA]",21,25,:portal,nil],
[:station_1_in,8051,3,"Paldea: Area Zero station_1_in [QA]",49,57,:station_in,1],
[:station_1_out,8052,1,"Paldea: Area Zero station_1_out [QA]",28,19,:station_out,1],
[:station_1_terminal,8052,2,"Paldea: Area Zero station_1_terminal [QA]",27,20,:station_terminal,1],
[:station_2_in,8051,4,"Paldea: Area Zero station_2_in [QA]",48,56,:station_in,2],
[:station_2_out,8053,1,"Paldea: Area Zero station_2_out [QA]",28,19,:station_out,2],
[:station_2_terminal,8053,2,"Paldea: Area Zero station_2_terminal [QA]",27,20,:station_terminal,2],
[:station_3_in,8051,5,"Paldea: Area Zero station_3_in [QA]",47,57,:station_in,3],
[:station_3_out,8054,1,"Paldea: Area Zero station_3_out [QA]",23,20,:station_out,3],
[:station_3_terminal,8054,2,"Paldea: Area Zero station_3_terminal [QA]",23,19,:station_terminal,3],
[:station_4_in,8051,6,"Paldea: Area Zero station_4_in [QA]",47,55,:station_in,4],
[:station_4_out,8055,1,"Paldea: Area Zero station_4_out [QA]",27,19,:station_out,4],
[:station_4_terminal,8055,2,"Paldea: Area Zero station_4_terminal [QA]",26,20,:station_terminal,4]
])

module PaldeaAreaZeroFinale
  G = PaldeaAreaZeroStoryGate
  A = G::A
  MAP = 8056
  ENDING = "paldea.story.base.ending.v1".freeze
  EDITIONS = {
    Scarlet: { professor: :SADA, guardian: :KORAIDON, ability: :ORICHALCUMPULSE,
      team: %i[SLITHERWING SCREAMTAIL BRUTEBONNET FLUTTERMANE SANDYSHOCKS ROARINGMOON].freeze,
      team_ability: :PROTOSYNTHESIS }.freeze,
    Violet: { professor: :TURO, guardian: :MIRAIDON, ability: :HADRONENGINE,
      team: %i[IRONMOTH IRONBUNDLE IRONHANDS IRONJUGULIS IRONTHORNS IRONVALIANT].freeze,
      team_ability: :QUARKDRIVE }.freeze,
  }.freeze

  def self.bind!(actor_rows)
    raise ArgumentError, "Area Zero finale already bound" if @actors
    mapped = {}
    actor_rows.each do |role, id, name, x, y|
      unless [:professor, :protocol, :farewell].include?(role) && !mapped.key?(role) &&
        id.is_a?(Integer) && id > 0 && x.is_a?(Integer) && x >= 0 && y.is_a?(Integer) && y >= 0 &&
        name.is_a?(String) && name.start_with?("Paldea: Zero Lab ")
        raise ArgumentError, "Invalid native finale event"
      end
      if mapped.values.any? { |r| r[0] == id || r[2,2] == [x,y] }
        raise ArgumentError, "Native finale events overlap"
      end
      mapped[role] = [id,name.dup.freeze,x,y].freeze
    end
    raise ArgumentError, "Incomplete native finale" unless mapped.length == 3
    @actors = mapped.freeze
  end

  def self.owned?(role, id, event, subject, player)
    return false unless @actors && subject && subject.map_id == MAP && event && player
    row = @actors[role]
    row && row[0] == id && event.equal?(subject.events[id]) &&
      [event.name,event.x,event.y]==row[1,3] && (event.x-player.x).abs+(event.y-player.y).abs<=1
  end

  def self.opening_edition(global)
    value=PaldeaOpeningCovePath::A.current_state(global)[PaldeaOpeningCove::VERSION]
    return :Scarlet if value=="scarlet"
    return :Violet if value=="violet"
    nil
  end

  PROFESSOR_MOVES={
    Scarlet: [
      %i[LUNGE LEECHLIFE LOWSWEEP ZENHEADBUTT].freeze,
      %i[PLAYROUGH DRAINPUNCH ICEPUNCH ZENHEADBUTT].freeze,
      %i[EARTHPOWER GIGADRAIN PAYBACK SUCKERPUNCH].freeze,
      %i[POWERGEM MYSTICALFIRE SHADOWBALL THUNDERBOLT].freeze,
      %i[DISCHARGE EARTHPOWER FLASHCANNON POWERGEM].freeze,
      %i[DRAGONCLAW NIGHTSLASH STONEEDGE EARTHQUAKE].freeze,
    ].freeze,
    Violet: [
      %i[SLUDGEWAVE FIERYDANCE DISCHARGE AIRSLASH].freeze,
      %i[DRILLPECK WATERPULSE FREEZEDRY SNOWSCAPE].freeze,
      %i[THUNDERPUNCH DRAINPUNCH IRONHEAD FAKEOUT].freeze,
      %i[AIRSLASH DARKPULSE FLAMETHROWER FLASHCANNON].freeze,
      %i[THUNDERPUNCH BRICKBREAK STONEEDGE EARTHQUAKE].freeze,
      %i[PSYCHOCUT BRICKBREAK SPIRITBREAK POISONJAB].freeze,
    ].freeze,
  }.freeze

  def self.professor_team(edition)
    info=EDITIONS.fetch(edition)
    info[:team].each_with_index.map do |species,i|
      [species,i==5 ? 67 : 66,info[:team_ability],PROFESSOR_MOVES.fetch(edition).fetch(i),nil,nil,(i==5 ? :BOOSTERENERGY : nil)]
    end
  end

  def self.persist(world, key, value)
    state=A.current_state(world)
    world.instance_variable_set(A::STORE,state.merge(key=>value).freeze)
  end

  # A passed-in native bridge must run an actual TrainerBattle; it returns
  # :won only for a genuine decision and never for a skip/debug path.
  # Protocol battle bridge must use a battle-local Lv68 companion roster
  # instead of swapping the persistent $player.party; do not mount without it.
  def self.activate(world:, role:, id:, event:, subject:, player:, edition:, bridge:)
    return :wrong_event unless owned?(role,id,event,subject,player)
    rules=EDITIONS[edition]
    return :locked unless rules && G.lab_allowed?(world)
    state=A.current_state(world)
    return :finished if state[ENDING]==true
    case role
    when :professor
      before=state[G::AI_CLEARED]
      return :already_won if before==rules[:professor]
      return :conflict if before
      return :retry unless bridge.professor(edition,professor_team(edition))==:won
      return :retry unless state==A.current_state(world) && owned?(role,id,event,subject,player)
      return :retry if bridge.is_a?(NativeBridge) && (!subject.equal?($game_map) || !world.equal?($PokemonGlobal) ||
        !player.equal?($game_player) || $game_temp.player_transferring || opening_edition(world)!=edition)
      persist(world,G::AI_CLEARED,rules[:professor])
      :professor_won
    when :protocol
      return :locked unless G.guardian_allowed?(world,edition)
      before=state[G::PROTOCOL_CLEARED]
      return :already_won if before==rules[:guardian]
      return :conflict if before
      return :retry unless bridge.protocol(edition,rules[:guardian],rules[:ability],72,68)==:won
      return :retry unless state==A.current_state(world) && owned?(role,id,event,subject,player)
      return :retry if bridge.is_a?(NativeBridge) && (!subject.equal?($game_map) || !world.equal?($PokemonGlobal) ||
        !player.equal?($game_player) || $game_temp.player_transferring || opening_edition(world)!=edition)
      persist(world,G::PROTOCOL_CLEARED,rules[:guardian])
      :protocol_won
    when :farewell
      return :locked unless G.credits_allowed?(world,edition)
      # The verified arrival in Mesagoza, not the battle bridge, awards the ending.
      :outro_ready
    else
      :wrong_event
    end
  end
end

# frozen_string_literal: true
# Opt-in, physical Zero Lab QA adapter. It needs the signed finale map and
# two registered portraits before using the stock battle engine.
module PaldeaAreaZeroFinale
  class NativeBridge
    KITS={
      Scarlet:{
        type: :PALDEA_QA_ZERO_SADA, flag:"BluePaldeaZeroSada", gender:1, label:"Sada",
        enemy: %i[GIGAIMPACT BULKUP TAUNT FLAMETHROWER].freeze, item: :HEATROCK,
        ally:%i[FLAMETHROWER COLLISIONCOURSE ENDURE TERABLAST].freeze, tera: :DRAGON,
      }.freeze,
      Violet:{
        type: :PALDEA_QA_ZERO_TURO, flag:"BluePaldeaZeroTuro", gender:0, label:"Turo",
        enemy: %i[HYPERBEAM CHARGE TAUNT POWERGEM].freeze, item: :TERRAINEXTENDER,
        ally:%i[POWERGEM ELECTRODRIFT ENDURE TERABLAST].freeze, tera: :DRAGON,
      }.freeze,
    }.freeze

    module LockedBag
      def pbItemMenu(*_args, &_block)
        pbDisplay("O Protocolo de Proteção bloqueou o acesso à Bolsa.")
        false
      end
    end

    def initialize(arrival:)
      raise ArgumentError, "Missing signed Area Zero arrival dispatcher" unless arrival.respond_to?(:call)
      @arrival=arrival
    end

    def professor(edition, team)
      kit=KITS[edition]
      return :unavailable unless kit && ready_map? && valid_hud?(kit) && defined?(PaldeaGymBattleKit)
      return :unavailable unless PaldeaGymBattleKit.register(kit[:type],kit[:flag],"IA",kit[:gender])
      rows=team.map do |species,level,ability,moves,_,tera,held_item|
        # Essentials trainer data requires the genderless numeric enum for paradox species.
        [species,level,ability,moves,2,tera,held_item]
      end
      return :retry unless PaldeaGymBattleKit.battle(kit[:type],kit[:label],rows)==1
      :won
    end

    def protocol(edition, guardian, ability, foe_level, ally_level)
      kit=KITS[edition]
      profile=EDITIONS[edition]
      return :unavailable unless kit && profile && ready_map? && valid_hud?(kit) &&
                                defined?(PaldeaGymBattleKit) && profile[:guardian]==guardian &&
                                profile[:ability]==ability && foe_level==72 && ally_level==68
      return :unavailable if @protocol_running || BattleCreationHelperMethods.skip_battle? ||
                             !$game_temp.battle_rules.empty? ||
                             !defined?(PaldeaBlackoutTravelQA) ||
                             !PaldeaBlackoutTravelQA.respond_to?(:finish_detached) ||
                             !PaldeaBlackoutTravelQA.owned?
      return :unavailable unless PaldeaGymBattleKit.register(kit[:type],kit[:flag],"IA",kit[:gender])
      return :unavailable unless GameData::Species.exists?(guardian) && GameData::Ability.exists?(ability) &&
        GameData::Item.exists?(kit[:item]) && (kit[:enemy]+kit[:ally]).all? { |m| GameData::Move.exists?(m) }
      opponent=Pokemon.new(guardian,foe_level)
      companion=Pokemon.new(guardian,ally_level)
      [[opponent,kit[:enemy]],[companion,kit[:ally]]].each do |pkmn,moves|
        pkmn.ability=ability
        pkmn.moves.clear
        moves.each { |m| pkmn.learn_move(m) }
        return :unavailable unless pkmn.moves.map(&:id)==moves && pkmn.ability_id==ability
      end
      opponent.item=kit[:item]
      companion.tera_type=kit[:tera] if companion.respond_to?(:tera_type=)
      foe=NPCTrainer.new(kit[:label],kit[:type])
      foe.party=[opponent]
      foe.items=[]
      scene=BattleCreationHelperMethods.create_battle_scene
      return :unavailable unless scene.respond_to?(:pbItemMenu) && scene.respond_to?(:pbDisplay)
      scene.singleton_class.prepend(LockedBag)
      battle_result=nil
      fight=nil
      completed=false
      closed=false
      battle_temp=$game_temp
      begin
        @protocol_running=true
        %w[single canLose cannotRun cannotSwitch noExp noMoney noPartner disablePokeBalls].each { |rule| setBattleRule(rule) }
        # Neither this setup nor recovery assigns or temporarily swaps $player.party.
        PaldeaAndroidEndgameScope.guardian(foe) do
          fight=Battle.new(scene,[companion],[opponent],[$player],[foe])
          fight.party1starts=[0]
          fight.party2starts=[0]
          fight.ally_items=[[]]
          fight.items=[[]]
          BattleCreationHelperMethods.prepare_battle(fight)
          battle_temp.clear_battle_rules
          next 0 unless PaldeaBlackoutTravelQA.matches?(fight)
          pbBattleAnimation(pbGetTrainerBattleBGM([foe]),1,[foe]) do
            pbSceneStandby { battle_result=fight.pbStartBattle }
          end
          completed=true
          battle_result
        end
      ensure
        begin
          # Consume only this fight's engine decision, not the enclosing music
          # or animation wrapper's return. Interrupted victory gets no credit.
          closed=PaldeaBlackoutTravelQA.finish_detached(fight,battle_result)
        ensure
          @protocol_running=false
          battle_temp.clear_battle_rules
        end
      end
      Input.update
      closed && completed && battle_result==1 && opponent.fainted? ? :won : :retry
    end

    def farewell(edition)
      @arrival.call(edition)==:arrived ? :arrived : :retry
    end

    private

    def ready_map?
      $game_map && $game_map.map_id==MAP && $player && $game_temp
    end

    def valid_hud?(kit)
      key=kit[:type]
      pbResolveBitmap("Graphics/Trainers/#{key}") && pbResolveBitmap("Graphics/Characters/trainer_#{key}")
    end
  end
end

# frozen_string_literal: true
module PaldeaAreaZeroFinaleScene
  F=PaldeaAreaZeroFinale
  G=PaldeaAreaZeroStoryGate

  def self.bind_gates!(rows)
    raise ArgumentError, "Zero Lab already bound" if @gates
    raise ArgumentError, "Unexpected Zero Lab doors" unless rows.keys.sort==[:elevator,:leave_chamber]
    @gates=rows.transform_values { |row| row.freeze }.freeze
  end

  def self.elevator?(role,id,event)
    return false unless @gates && $game_map && $game_map.map_id==F::MAP && $game_player
    owned=@gates[role]
    return false unless owned && event && event.equal?($game_map.events[id]) &&
                         owned==[id,event.name,event.x,event.y] &&
                         (event.x-$game_player.x).abs+(event.y-$game_player.y).abs<=1
    role==:leave_chamber || ($PokemonGlobal && G.lab_allowed?($PokemonGlobal))
  end

  def self.act(role,id,event)
    return :locked unless $PokemonGlobal && defined?(PaldeaOpeningCovePath::A) &&
                          defined?(PaldeaOpeningCove::VERSION)
    # Return/credits remain deliberately sealed until the actual Mesagoza
    # destination has an independent signed arrival receipt.
    @bridge ||= F::NativeBridge.new(arrival: ->(_edition) { :retry })
    result=F.activate(world:$PokemonGlobal,role:role,id:id,event:event,subject:$game_map,
                      player:$game_player,edition:F.opening_edition($PokemonGlobal),bridge:@bridge)
    say = case result
          when :professor_won
            "O programa de defesa assumiu o controle da máquina do tempo."
          when :protocol_won
            "Seu companheiro venceu. O programa de defesa foi interrompido."
          when :outro_ready
            "O retorno à Academia ainda não está ligado nesta versão de teste."
          when :retry
            "A máquina continua ativa. Prepare-se para tentar novamente."
          when :locked
            role==:protocol ? "É preciso derrotar a inteligência artificial primeiro." : nil
          end
    pbMessage(say) if say
    result
  end
end

PaldeaAreaZeroFinale.bind!([
[:professor,4,"Paldea: Zero Lab professor [QA]",67,22],
[:protocol,5,"Paldea: Zero Lab protocol [QA]",67,21],
[:farewell,6,"Paldea: Zero Lab farewell [QA]",65,23]
])
PaldeaAreaZeroFinaleScene.bind_gates!({
:elevator=>[2,"Paldea: Zero Lab elevator [QA]",21,24],
:leave_chamber=>[3,"Paldea: Zero Lab leave_chamber [QA]",67,23]
})

# frozen_string_literal: true
# Award The Way Home only after an owned finale interaction and real arrival
# in Mesagoza. No actor is mounted or credits scheduled merely by loading this.
module PaldeaAreaZeroReturn
  F=PaldeaAreaZeroFinale
  G=PaldeaAreaZeroStoryGate
  A=G::A
  PENDING="paldea.story.area_zero.pending_home.v1".freeze
  TOWN=8002

  def self.bind_arrival!(row)
    raise ArgumentError, "Area Zero arrival already bound" if @arrival
    map,id,label,x,y=row
    raise ArgumentError, "Unexpected Mesagoza landing" unless map==TOWN && id.is_a?(Integer) && id>0 &&
      label=="Paldea: The Way Home arrival [QA]" && [x,y].all? { |n| n.is_a?(Integer) && n>=0 }
    @arrival=[map,id,label.dup.freeze,x,y].freeze
  end

  def self.begin_return(world:, id:, event:, lab:, player:, edition:)
    return :locked unless @arrival && world && F.owned?(:farewell,id,event,lab,player) &&
                          G.credits_allowed?(world,edition)
    state=A.current_state(world)
    return :ended if state[F::ENDING]==true
    pending=[edition.to_s, F::MAP, TOWN, @arrival[3], @arrival[4]].freeze
    before=state[PENDING]
    return :wrong_edition if before && before!=pending
    world.instance_variable_set(A::STORE,state.merge(PENDING=>pending).freeze) unless before
    :ready
  end

  def self.bound_event?(map,id,event)
    return false unless @arrival && map && event
    mid,native_id,label,x,y=@arrival
    map.map_id==mid && id==native_id && event.equal?(map.events[id]) &&
      [event.name,event.x,event.y]==[label,x,y]
  end

  def self.at_home?(map,id,event,player)
    player && bound_event?(map,id,event) &&
      (player.x-event.x).abs+(player.y-event.y).abs<=1
  end

  def self.pending_home?(world,edition)
    return false unless @arrival && world && G.credits_allowed?(world,edition)
    state=A.current_state(world)
    state[F::ENDING]!=true && state[PENDING]==[edition.to_s,F::MAP,TOWN,@arrival[3],@arrival[4]]
  end

  def self.finish(world:, id:, event:, map:, player:, edition:, roll_credits:)
    return :wrong_arrival unless world && at_home?(map,id,event,player)
    return :locked unless G.credits_allowed?(world,edition)
    state=A.current_state(world)
    return :ended if state[F::ENDING]==true
    pending=[edition.to_s,F::MAP,TOWN,@arrival[3],@arrival[4]]
    return :locked unless state[PENDING]==pending
    # Playback must return after the native local scene finishes. If loading,
    # playback or returning to the map fails, keep pending and offer retry.
    return :retry unless roll_credits.call(edition)==:complete && at_home?(map,id,event,player)
    latest=A.current_state(world)
    return :ended if latest[F::ENDING]==true
    return :locked unless latest[PENDING]==pending && G.credits_allowed?(world,edition)
    after=latest.dup
    after.delete(PENDING)
    world.instance_variable_set(A::STORE,after.merge(F::ENDING=>true).freeze)
    :ended
  end
end

# frozen_string_literal: true
# This local ending returns to normal play; it does not run the global
# engine's game-over/title reset or access any save files.
module PaldeaAreaZeroReturnScene
  R=PaldeaAreaZeroReturn
  F=PaldeaAreaZeroFinale
  TEXT={
    Scarlet:"Koraidon caminha ao seu lado. Por um instante, você olha para trás, na direção da cratera.",
    Violet:"Miraidon segue ao seu lado. Por um instante, você olha para trás, na direção da cratera."
  }.freeze

  def self.leave?(id,event)
    return false unless $PokemonGlobal && defined?(PaldeaOpeningCovePath::A) &&
                        defined?(PaldeaOpeningCove::VERSION)
    edition=F.opening_edition($PokemonGlobal)
    accepted=R.begin_return(world:$PokemonGlobal,id:id,event:event,lab:$game_map,player:$game_player,
                            edition:edition)
    if accepted==:ready
      pbMessage("Seus amigos esperam perto da saída. Vocês decidem voltar juntos para Mesagoza.")
      return true
    end
    # Keep the exit non-blocking for a player coming back after the ending.
    accepted==:ended && F.owned?(:farewell,id,event,$game_map,$game_player)
  end

  def self.credits(id,event)
    return :locked unless $PokemonGlobal && defined?(PaldeaOpeningCovePath::A) &&
                           defined?(PaldeaOpeningCove::VERSION)
    world=$PokemonGlobal
    map=$game_map
    player=$game_player
    temp=$game_temp
    edition=F.opening_edition(world)
    return :retry if @credits_running || !temp || temp.in_battle || temp.player_transferring
    still_at_home=-> {
      $PokemonGlobal.equal?(world) && $game_map.equal?(map) &&
        $game_player.equal?(player) && $game_temp.equal?(temp) &&
        !temp.in_battle && !temp.player_transferring &&
        F.opening_edition(world)==edition && R.at_home?(map,id,event,player)
    }
    begin
      @credits_running=true
      result=R.finish(world:world,id:id,event:event,map:map,player:player,edition:edition,
                      roll_credits: ->(selected) {
        story=TEXT[selected]
        next :retry unless story && still_at_home.call
        pbMessage(story)
        next :retry unless still_at_home.call
        pbMessage("Nemona: Lá fora ainda tem muito para explorar. Vamos juntos na próxima?")
        next :retry unless still_at_home.call
        pbMessage("O Caminho de Casa\nPokémon Scarlet e Violet: história original por GAME FREAK.\nAdaptação: Pokémon Blue — Desastre Paradoxal.")
        still_at_home.call ? :complete : :retry
      })
      sync_arrival if result==:ended
      result
    ensure
      @credits_running=false
    end
  end
end

PaldeaAreaZeroReturn.bind_arrival!([8002,18,"Paldea: The Way Home arrival [QA]",49,70])

module PaldeaAreaZeroReturnScene
  def self.sync_arrival
    return unless $game_map && $game_map.map_id==R::TOWN && $game_self_switches && $PokemonGlobal
    event=$game_map.events[18]
    return unless R.bound_event?($game_map,18,event)
    key=[R::TOWN,18,"A"]
    edition=F.opening_edition($PokemonGlobal)
    visible=!!R.pending_home?($PokemonGlobal,edition)
    return if !!$game_self_switches[key]==visible
    $game_self_switches[key]=visible
    $game_map.need_refresh=true
  end
end
EventHandlers.add(:on_enter_map,:mapid_zero_return,proc { |*_| PaldeaAreaZeroReturnScene.sync_arrival })


# Base story routing: the same lab event contains two native transfer branches.
# An old expansion marker must not take priority over the main laboratory.
module PaldeaZeroLabBranchQA
  MAP=8056
  KEY=2
  POS=[21,24].freeze
  LABEL="Paldea: Zero Lab elevator [QA]".freeze
  OLD="PaldeaIndigoDepthsEntry.elevator?(@event_id,get_character(0))".freeze
  GUARD="PaldeaZeroLabBranchQA.indigo_branch?(@event_id,get_character(0))".freeze

  def self.owned?(map,id,event)
    map && map.map_id==MAP && id==KEY && event && map.events[id].equal?(event) &&
      event.name==LABEL && [event.x,event.y]==POS &&
      PaldeaIntegrated.approved?(MAP)
  end

  def self.indigo_branch?(id,event)
    return false unless owned?($game_map,id,event) && $PokemonGlobal &&
      defined?(PaldeaIndigoDepthsEntry) && PaldeaIndigoDepthsEntry.respond_to?(:elevator?)
    world=$PokemonGlobal
    edition=PaldeaAreaZeroFinale.opening_edition(world)
    state=PaldeaAreaZeroStoryGate::A.current_state(world)
    return false unless state[PaldeaAreaZeroFinale::ENDING]==true &&
      PaldeaAreaZeroStoryGate.credits_allowed?(world,edition)
    # Return control to the original branch. This guard never grants DLC access.
    PaldeaIndigoDepthsEntry.elevator?(id,event)
  end

  module EventBinding
    def refresh(*args,&block)
      value=super
      return value unless map && map.map_id==MAP && id==KEY && name==LABEL &&
        [x,y]==POS && @event && @event.pages.size==1 && @page && @page.trigger==1 &&
        @list.is_a?(Array) && PaldeaIntegrated.approved?(MAP)
      redirects=@list.select { |c| c.code==201 }.map(&:parameters)
      return value unless redirects==[[0,8057,85,30,8,0],[0,8056,57,19,2,0]]
      first=@list.each_index.select { |i| @list[i].code==111 && @list[i].parameters==[12,OLD] }
      return value unless first.length==1 && @list.any? { |c|
        c.code==111 && c.parameters==[12,"PaldeaAreaZeroFinaleScene.elevator?(:elevator,@event_id,get_character(0))"]
      }
      @list=@list.dup
      previous=@list[first[0]]
      @list[first[0]]=RPG::EventCommand.new(111,previous.indent,[12,GUARD])
      value
    end
  end

  def self.bind!(approved_copy:)
    return false unless approved_copy.equal?(true) &&
      defined?(Game_Event) && Game_Event.method_defined?(:refresh) &&
      defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(MAP)
    Game_Event.prepend(EventBinding) unless Game_Event.ancestors.include?(EventBinding)
    true
  end
end
