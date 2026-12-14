# Galar-only first Motostoke visit. Requires a signed city/room/actor
# cohort plus the original owner's route receipt. No publish-time pins.
module BlueGalarMotostokeFirstVisit
  PINS={}.freeze
  KEY=:@blue_galar_motostoke_first_visit_v1
  LEON_CARD=:BLUE_GALAR_LEON_LEAGUE_CARD
  ENDORSEMENT=:BLUE_GALAR_ENDORSEMENT
  STARTER_GIFT={GROOKEY: :MIRACLESEED,SCORBUNNY: :CHARCOAL,SOBBLE: :MYSTICWATER}.freeze
  CONTACTS=[:center_sonia,:lower_leon,:lobby_registrar].freeze
  STEPS=[:arrived,:card,:leon,:registered].freeze

  def self.activate!(revision:,**deps)
    raise ArgumentError,"no approved Motostoke actor/role cohort" unless !@chapter && PINS.key?(revision)
    @chapter=Chapter.new(revision,PINS.fetch(revision),**deps)
  end

  def self.active
    @chapter
  end

  class Chapter
    def initialize(revision,pin,contact:,starter:,reached_city:,reached_upper:,valid_endorsement:)
      raise ArgumentError,"wrong first visit source roles" unless
        [revision,pin].all?{|v|v.is_a?(String)&&v.match?(/\A[a-f0-9]{64}\z/)} &&
        [contact,starter,reached_city,reached_upper,valid_endorsement].all?{|v|v.is_a?(Proc)}
      @pin=pin.dup.freeze
      @contact,@starter,@arrived,@upper,@endorsement=contact,starter,reached_city,reached_upper,valid_endorsement
    end

    def lift_entitled?(meta)
      who=identity
      return false unless who && who[0].equal?(meta)
      r=state(who)
      !!(r && [:leon,:registered].include?(r[:step]))
    end

    def registered?(meta)
      who=identity
      r=who&&who[0].equal?(meta)&&state(who)
      !!(r&&r[:step]==:registered)
    end

    def jersey
      who=identity
      return nil unless who
      r=state(who)
      r[:jersey] if r && r[:step]==:registered
    end

    def play(stage,i)
      return false if @busy || !CONTACTS.include?(stage)
      who=identity
      return false unless who && physical?(stage,i)
      r=state(who)
      return false unless r
      @busy=true
      case stage
      when :center_sonia then sonia(r,who,i)
      when :lower_leon then leon(r,who,i)
      else register(r,who,i)
      end
    ensure
      @busy=false if r
    end

    private

    def identity
      return nil unless $PokemonGlobal && $player && $bag
      r=@starter.call($PokemonGlobal)
      return nil unless r.is_a?(Hash) && r[:owner_id]==$player.id && r[:personal_id].is_a?(Integer) &&
        STARTER_GIFT.key?(r[:species])
      [$PokemonGlobal,$player,$bag,r[:personal_id],r[:species]].freeze
    end

    def state(who)
      base={schema:1,owner:who[1].id,starter:who[3],species:who[4],step: :arrived,jersey:nil}.freeze
      return @arrived.call(who[0])==true ? base : nil unless who[0].instance_variable_defined?(KEY)
      r=who[0].instance_variable_get(KEY)
      return nil unless r.is_a?(Hash) && r.keys.sort==base.keys.sort &&
         r.values_at(:schema,:owner,:starter,:species)==base.values_at(:schema,:owner,:starter,:species) &&
         STEPS.include?(r[:step])
      return nil unless r[:step]==:registered ? (r[:jersey].is_a?(String) && r[:jersey].match?(/\A\d{3}\z/)) : r[:jersey].nil?
      r
    end

    def physical?(k,i)
      $game_system && $scene && i && i.equal?($game_system.map_interpreter) && i.running? &&
        $game_temp && !$game_temp.player_transferring && !$game_temp.in_battle &&
        @contact.call(k,i,@pin)==true
    end

    def same?(who,r,k,i)
      live=identity
      live && live[0].equal?(who[0]) && live[1].equal?(who[1]) && live[2].equal?(who[2]) &&
        live[3,2]==who[3,2] && state(live)==r && physical?(k,i)
    end

    def sonia(r,who,i)
      return true unless r[:step]==:arrived
      b=who[2]
      return false unless GameData::Item.exists?(LEON_CARD) && [0,1].include?(b.quantity(LEON_CARD))
      pbMessage("Sonia: Este é o Cartão da Liga do Leon. O estádio fica na parte alta da cidade, depois do elevador.")
      return false unless same?(who,r,:center_sonia,i)
      received=b.quantity(LEON_CARD)==1 || pbReceiveItem(LEON_CARD,1)
      return false unless received && b.quantity(LEON_CARD)==1 && same?(who,r,:center_sonia,i)
      who[0].instance_variable_set(KEY,r.merge(step: :card).freeze)
      true
    end

    def leon(r,who,i)
      return true if [:leon,:registered].include?(r[:step])
      return false unless r[:step]==:card && who[2].quantity(LEON_CARD)==1
      b=who[2]
      item=STARTER_GIFT.fetch(who[4])
      return false unless GameData::Item.exists?(item)
      pbMessage("Leon: Leve este item para o seu Pokémon inicial. O elevador leva ao estádio.")
      return false unless same?(who,r,:lower_leon,i)
      old=b.quantity(item)
      return false unless pbReceiveItem(item,1) && same?(who,r,:lower_leon,i) && b.quantity(item)==old+1
      who[0].instance_variable_set(KEY,r.merge(step: :leon).freeze)
      true
    end

    def register(r,who,i)
      return true if r[:step]==:registered
      return false unless r[:step]==:leon && who[2].quantity(ENDORSEMENT)==1 &&
        @endorsement.call(who[0])==true && @upper.call(who[0])==true
      opts=ChooseNumberParams.new
      opts.setRange(0,999)
      opts.setDefaultValue(0)
      opts.setCancelValue(-1)
      number=pbMessageChooseNumber("Escolha o número do seu uniforme.",opts)
      return false unless number.is_a?(Integer) && number.between?(0,999) && same?(who,r,:lobby_registrar,i)
      digits=format("%03d",number)
      return false unless pbConfirmMessage("Confirmar o uniforme número #{digits}?") &&
        same?(who,r,:lobby_registrar,i) && who[2].quantity(ENDORSEMENT)==1 &&
        @endorsement.call(who[0])==true && @upper.call(who[0])==true
      who[0].instance_variable_set(KEY,r.merge(step: :registered,jersey:digits.freeze).freeze)
      true
    end
  end
  private_constant :Chapter
end
