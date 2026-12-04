# Parked Essentials fixture helper. No mount, entry point, file I/O, save or registry.
module BlueMapIDGalarStarterScratch
  COURT = [7000,27,19].freeze
  SLOT = "galar.b01e.postwick.initial_partner".freeze
  MEETING = "galar:wedgehurst:first_leon_meeting".freeze
  MEETING_APPROACH = [7001,14,13].freeze
  LEVEL = 5
  MOVES = {
    GROOKEY: [:SCRATCH,:GROWL].freeze,
    SCORBUNNY: [:TACKLE,:GROWL].freeze,
    SOBBLE: [:POUND,:GROWL].freeze,
  }.freeze
  CROSSINGS = [
    [[7000,25,0].freeze,[7011,14,25].freeze].freeze,
    [[7011,17,0].freeze,[7001,16,29].freeze].freeze,
    [[7001,16,29].freeze,[7011,17,0].freeze].freeze,
    [[7011,14,25].freeze,[7000,25,0].freeze].freeze,
  ].freeze

  # Created once by the scratch probe after Game.start_new. No receipt reader:
  # the contact must go through the real actor in this process and profile.
  class Session
    attr_reader :receipt

    def initialize(trainer, factory)
      @trainer = trainer
      @factory = factory
      @crossings = 0
      @met = false
      @receipt = nil
      @invalid = false
      @granting = false
    end

    def position
      [$game_map.map_id,$game_player.x,$game_player.y]
    end

    def current?
      !@invalid && @trainer.equal?($player) && @factory.equal?($map_factory)
    end

    def observe_native_crossing(before, after)
      return false unless current?
      if position != after || CROSSINGS[@crossings] != [before,after] || (@crossings >= 2 && !@met)
        @invalid = true
        return false
      end
      @crossings += 1
      true
    end

    def meet_native_actor
      return false unless current? && @crossings == 2 && !@met && position == MEETING_APPROACH
      # The helper checks graphics, coordinate, native Action and interpreter.
      @met = BlueMapIDGalarLeonMeetingActor.contact == MEETING && position == MEETING_APPROACH
    end

    def state
      return :unwitnessed unless current? && @met && @crossings == CROSSINGS.length && position == COURT
      return :already_granted if @receipt || @granting
      return :party_full if @trainer.party_full? || @trainer.party.length >= 6
      :ready
    end

    # Future attached scratch scene will call this from its real local Action.
    # It uses ordinary Essentials menu and confirmation; no pretend input.
    def offer(&on_stage)
      ready = state
      return ready unless ready == :ready
      choices = MOVES.keys
      commands = choices.map { |species| GameData::Species.get(species).name }
      commands << _INTL("Agora não")
      prompt = _INTL("Leon: Escolha seu primeiro parceiro de Galar.")
      idx = on_stage ? witnessed_commands(prompt,commands,:choice,&on_stage) : pbMessage(prompt,commands,-1)
      return :declined unless idx.is_a?(Integer) && idx >= 0 && idx < choices.length
      choice = choices.fetch(idx)
      confirm = _INTL("Escolher {1}?",commands.fetch(idx))
      agreed = on_stage ? witnessed_commands(confirm,[_INTL("Sim"),_INTL("Não")],:confirm,&on_stage) == 0 :
        pbConfirmMessage(confirm)
      return :declined unless agreed
      grant_confirmed(choice)
    end

    private

    def witnessed_commands(prompt,commands,phase)
      window = pbCreateMessageWindow
      begin
        window.letterbyletter = false
        window.text = prompt
        pbShowCommands(window,commands,-1) { yield phase }
      ensure
        pbDisposeMessageWindow(window)
      end
    end

    def grant_confirmed(choice)
      return state unless state == :ready
      return :declined unless MOVES.key?(choice)
      cmoves = MOVES.fetch(choice)
      GameData::Species.get(choice)
      cmoves.each { |move| GameData::Move.get(move) }
      before = @trainer.party.dup
      partner = Pokemon.new(choice,LEVEL,@trainer,false)
      partner.forget_all_moves
      cmoves.each { |move| partner.learn_move(move) }
      return :bad_pokemon unless partner.species == choice && partner.level == LEVEL &&
        partner.moves.map(&:id) == cmoves
      @granting = true
      begin
        # Unlike the general gift helper, the standard party-only API may not
        # send a starter to storage. The full party is rejected twice.
        return :party_full if @trainer.party_full? || @trainer.party.length >= 6
        return :not_added unless pbAddToPartySilent(partner)
        unless @trainer.party.length == before.length + 1 &&
          before.each_with_index.all? { |mon,slot| @trainer.party[slot].equal?(mon) } &&
          @trainer.party.last.equal?(partner)
          raise "starter grant did not append exactly one partner without replacing a member"
        end
        @receipt = {slot:SLOT,species:choice,level:LEVEL,index:before.length}.freeze
      ensure
        @granting = false
      end
      :granted
    end
  end
end
