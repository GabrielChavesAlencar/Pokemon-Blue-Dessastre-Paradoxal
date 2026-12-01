# Hosted, disposable QA only. Uses the production event interpreter, battle,
# trainer roster, type checks, and badge registry. No synthetic result/award.
module JohtoFalknerNativeBattleCheck
  EXPECT_EVENT = "BlueJohtoViolet.falkner".freeze
  STAGE = "Data/blue-johto-falkner-proof-stage.txt".freeze

  def self.need(condition, message)
    raise "Falkner QA: #{message}" unless condition
  end

  def self.phase(name)
    File.binwrite(STAGE,name)
  end

  # Per-instance input adapter on the native graphical scene. Deluxe Battle
  # Kit calls graphical sprite/midbattle methods that the stock debug scene
  # does not implement. Let the real scene own them, not a list of no-ops.
  module Commands
    def pbStartBattle(battle)
      super
      @foes = battle.pbParty(1).compact
      trainer = Array(battle.opponent).first
      JohtoFalknerNativeBattleCheck.need(
        Array(battle.opponent).length == 1 &&
        trainer && trainer.trainer_type == :BLUE_JOHTO_FALKNER && trainer.name == "Falkner" &&
        trainer.version == JohtoFalknerNativeBattleCheck.version &&
        battle.decision == 0 && @foes.length == JohtoFalknerNativeBattleCheck.expected_foes &&
        @foes.all? { |p| p.hp > 0 },
        "a batalha não começou com o treinador, a versão e os Pokémon vivos esperados")
      @party_began = @foes.map { |p| [p.species.to_s,p.level] }
      @choices = 0
      JohtoFalknerNativeBattleCheck.phase("NATIVE_COMMANDS")
    end

    def pbCommandMenu(*)
      0
    end

    def pbDisplayConfirmMessage(*)
      false
    end

    # A final paused message can wait for hardware input indefinitely on a
    # runner; use the native brief-message renderer (and forward its block).
    def pbDisplayPausedMessage(text,&animation)
      pbDisplayMessage(text,true,&animation)
    end

    def pbFightMenu(index,*_mechanics)
      battler = @battle.battlers[index]
      move = battler.moves.index { |m| m && m.id == :THUNDERBOLT }
      JohtoFalknerNativeBattleCheck.need(move && @choices < 20 && (yield move),
                                         "motor recusou a escolha de Thunderbolt")
      @choices += 1
    end

    def pbEndBattle(result)
      JohtoFalknerNativeBattleCheck.witness << {
        :ended=>result, :decision=>@battle.decision, :choices=>@choices, :party=>@party_began,
        :hp=>@foes.map(&:hp), :not_awarded_in_battle=>!BlueJohtoViolet.badge_earned?
      }
      super
    end
  end

  module SceneSelector
    def create_battle_scene
      scene = super
      return scene unless JohtoFalknerNativeBattleCheck.active?
      JohtoFalknerNativeBattleCheck.need(scene.is_a?(Battle::Scene) &&
        scene.respond_to?(:pbUpdateSubstituteSprite,true) &&
        scene.respond_to?(:pbForceEndSpeech,true),
        "cena gráfica nativa/DBK não está disponível")
      scene.extend(Commands)
      scene
    end
  end

  module Dialogue
    # Ignore only the three non-interactive dialogue boxes from this module;
    # retain their occurrence for proof of the real handler's gate decisions.
    def pbMessage(text, *_unused)
      if JohtoFalknerNativeBattleCheck.active?
        JohtoFalknerNativeBattleCheck.lines << text.to_s
      else
        super
      end
    end
  end

  def self.active?; @active == true; end
  def self.version; @version; end
  def self.expected_foes; @expected_foes; end
  def self.lines; @lines; end
  def self.witness; @witness; end

  module RouteGateDialogue
    def pbMessage(text,*rest)
      if JohtoFalknerNativeBattleCheck.gate_lines
        JohtoFalknerNativeBattleCheck.gate_lines << text.to_s
      else
        super
      end
    end
  end

  def self.gate_lines; @gate_lines; end

  def self.route_gate_dialogue
    @gate_lines=[]
    result=yield
    [result,@gate_lines.dup]
  ensure
    @gate_lines=nil
  end

  def self.with_johto_region_state
    need(defined?(BlueRegions) && defined?(BlueRegionData) && defined?(BlueRegionTravel) &&
         !defined?(BlueJohtoPilot) && !defined?(BlueJohtoViolet),
         "base não tem os módulos regionais reais ou já contém um piloto aberto")
    load "Data/blue-johto-falkner-pilot-source.rb"
    load "Data/blue-johto-falkner-violet-source.rb"
    BlueJohtoPilot.singleton_class.prepend(RouteGateDialogue)
    original=[$PokemonGlobal.blue_regions]
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    result=yield state
    need($PokemonGlobal.blue_regions.equal?(state),"estado foi substituído entre gate e batalha")
    result
  ensure
    $PokemonGlobal.blue_regions=original.first if original
  end

  def self.interact(scene,event,armed_at)
    need(JohtoOpeningNativeCheck.position == armed_at && !pbMapInterpreter.running? && !event.starting,
         "interação não começou no piso em frente a Falkner")
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && event.starting,
         "motor não acionou o treinador pelo botão de ação")
    deadline=System.uptime+90
    loop do
      Graphics.update
      Input.update
      scene.update
      break if !event.starting && !pbMapInterpreter.running?
      need(System.uptime < deadline,"o evento nativo não retornou")
    end
    need(JohtoOpeningNativeCheck.position == armed_at,"evento deixou o mapa/posição")
  end

  def self.no_badge(state,prior_witnesses)
    BlueRegions.local_achievements(state,"JOHTO").empty? &&
      !BlueJohtoViolet.badge_earned? && @witness.length == prior_witnesses &&
      BlueJohtoPilot.progress["violet_falkner_defeated"] != true
  end

  def self.run(scene,event,armed_at,teams,state)
    need(defined?(BattleCreationHelperMethods) && defined?(TrainerBattle) &&
         defined?(BlueJohtoPilot) && defined?(BlueJohtoViolet) &&
         $PokemonGlobal.blue_regions.equal?(state),
         "base não tem os módulos reais ou perdeu o estado unificado do ensaio")
    need(event.trigger==0 && event.list.map(&:code)==[355,0] &&
         event.list.first.parameters==[EXPECT_EVENT], "handler original ausente do evento")
    BattleCreationHelperMethods.singleton_class.prepend(SceneSelector)
    BlueJohtoViolet.singleton_class.prepend(Dialogue)

    original = [$player.party.dup,$player.money,$player.badges.dup]
    marker = BlueJohtoViolet::READY_FILE
    marker_created=false
    @lines=[]; @witness=[]
    begin
      need(!File.exist?(marker) && !File.symlink?(marker),
           "marcador de prontidão já existe, recusando tocar no estado")
      flags=BlueJohtoPilot.progress
      need(flags.is_a?(Hash) && BlueRegions.field_access(state,"JOHTO","ROCK_SMASH",true)==:badge &&
           !$DEBUG && !Input.press?(Input::CTRL) && !$game_switches[97] && no_badge(state,0),
           "ambiente inicial inválido ou bypass de batalha")
      @active=true

      phase("EARLY_GATE")
      interact(scene,event,armed_at)
      need(@lines.length==1 && !BlueJohtoViolet.can_challenge? && no_badge(state,0),
           "evento inicial não bloqueou sem o início de história")
      @lines.clear
      # The starter/rival progression is precondition fixture only (not earned here).
      flags["starter"]="CHIKORITA"
      flags["rival_fought"]=true
      need(BlueJohtoViolet.can_challenge? && !BlueJohtoViolet.trainers_ready?,
           "os flags precursores ou marcador ausente não chegaram ao handler")
      phase("UNREADY_GATE")
      interact(scene,event,armed_at)
      need(@lines.length==1 && no_badge(state,0),
           "evento sem marcador iniciou batalha ou concedeu Zephyr")
      @lines.clear

      @version=BlueJohtoViolet.trainer_version
      @expected_foes=teams.fetch(@version).length
      attacker=Pokemon.new(:PIKACHU,100)
      attacker.learn_move(:THUNDERBOLT)
      $player.party.replace([attacker])
      need(attacker.moves.any? { |m| m.id==:THUNDERBOLT } && $player.able_pokemon_count==1 &&
           !BattleCreationHelperMethods.skip_battle?,
           "o Pokémon de teste não pode usar Thunderbolt legalmente ou batalha seria ignorada")
      File.open(marker,File::WRONLY|File::CREAT|File::EXCL) { |f| f.write(BlueJohtoViolet::READY_VALUE) }
      marker_created=true
      need(BlueJohtoViolet.trainers_ready?,"marcador efêmero não abriu o desafio real")

      phase("FALKNER_FIGHT")
      interact(scene,event,armed_at)
      end_state = @witness.first
      need(@witness.length==1 && end_state[:ended]==1 && end_state[:decision]==1 &&
           end_state[:choices]>=@expected_foes && end_state[:hp].length==@expected_foes &&
           end_state[:hp].all? { |hp| hp==0 } && end_state[:not_awarded_in_battle],
           "vitória, KOs ou ordem de concessão não comprovados no combate nativo")
      need(BlueRegions.local_achievements(state,"JOHTO")==["ZEPHYR"] &&
           flags["violet_falkner_defeated"]==true && $player.badges==original[2] &&
           BlueRegions.field_access(state,"JOHTO","ROCK_SMASH",true)==:allowed &&
           BlueRegions.field_access(state,"JOHTO","ROCK_SMASH",false)==:tool,
           "Zephyr local, flags ou requisito separado de ferramenta divergiram")
      @lines.clear
      phase("DUPLICATE_GATE")
      interact(scene,event,armed_at)
      need(@witness.length==1 && BlueRegions.local_achievements(state,"JOHTO")==["ZEPHYR"] &&
           @lines.length==1,
           "a repetição disparou outro combate ou outro badge")
      phase("FALKNER_SUCCESS")
      {"version"=>@version,"decision"=>end_state[:decision],"choices"=>end_state[:choices],
       "foes"=>end_state[:party],"ko"=>end_state[:hp].length,"awarded"=>1,
       "refused"=>2,"runs"=>@witness.length}
    ensure
      @active=false
      if original
        $player.party.replace(original[0])
        $player.money=original[1]
        $player.badges.replace(original[2])
      end
      File.delete(marker) if marker_created && File.file?(marker)
    end
  end
end
