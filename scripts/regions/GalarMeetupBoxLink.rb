# MapID Galar: Sonia's first Wild Area stop gives the existing stock Box Link.
# This is a story contact, not an override of PC, bag, storage or menu rules.
module BlueGalarMeetupBoxLink
  ITEM=:POKEMONBOXLINK
  KEY=:@blue_galar_meetup_box_link_v1
  MAP=7038
  ID=7316
  ACTOR=[13,10].freeze
  STAND=[13,11,8].freeze
  NAME="GALAR_FIRST_MEETUP_SONIA_BOX"
  SPRITE="trainer_BLUE_GALAR_SONIA_QA" # Replace only with credited, approved equivalent.
  PINS={}.freeze

  def self.install!(revision:,attest:,owner:,rail:)
    raise ArgumentError,"unsigned Meetup Sonia source" unless !@context && PINS.key?(revision) &&
      [attest,owner,rail].all?{|f|f.is_a?(Proc)}
    @context=Context.new(PINS.fetch(revision),attest,owner,rail)
  end

  def self.interact(i)
    !!(@context && @context.play(i))
  end

  class Context
    def initialize(sha,attest,owner,rail)
      raise ArgumentError,"wrong approved Meetup role hash" unless sha.is_a?(String) && sha.match?(/\A[a-f0-9]{64}\z/)
      @sha,@verify,@owner,@rail=sha.dup.freeze,attest,owner,rail
    end

    def play(i)
      return false if @talking || !contact?(i)
      who=current
      return false unless who && available?
      meta,player,starter,bag=who
      held=bag.quantity(ITEM)
      return false unless [0,1].include?(held)
      if meta.instance_variable_defined?(KEY)
        prior=meta.instance_variable_get(KEY)
        return false unless prior.is_a?(Hash) && prior.keys.sort==[:owner,:schema,:starter,:status].sort &&
          prior.values_at(:schema,:owner,:starter)==[1,player.id,starter] &&
          [:received,:already_owned].include?(prior[:status])
        return held==1 # No reissue even if an old modified save removed its prior key.
      end
      item=GameData::Item.try_get(ITEM)
      return false unless item && item.id==ITEM
      @talking=true
      begin
        if held==0
          pbMessage("Sonia: Este é o Elo de Caixas Pokémon. Você pode acessar suas caixas nos lugares em que o jogo permite.")
          return false unless same?(current,who) && contact?(i) && available? && bag.quantity(ITEM)==0
          success=pbReceiveItem(ITEM,1)
          return false unless success && same?(current,who) && contact?(i) && available? &&
             bag.quantity(ITEM)==1
        end
        meta.instance_variable_set(KEY,{schema:1,owner:player.id,starter:starter,
          status:held==0 ? :received : :already_owned}.freeze)
        true
      ensure
        @talking=false
      end
    end

    private

    def contact?(i)
      $game_map && $game_map.map_id==MAP && [$game_map.width,$game_map.height]==[24,20] &&
        $game_player && [$game_player.x,$game_player.y,$game_player.direction]==STAND &&
        $game_system && i && i.equal?($game_system.map_interpreter) && i.running? &&
        $game_temp && !$game_temp.player_transferring && !$game_temp.in_battle &&
        @verify.call($game_map,:meetup,@sha)==true && actor?(i)
    end

    def actor?(i)
      e=$game_map.events[ID]
      e && e.map_id==MAP && e.name==NAME && [e.x,e.y]==ACTOR &&
        e.character_name==SPRITE && e.trigger==0 && e.equal?(i.get_self) &&
        e.list.equal?(i.instance_variable_get(:@list)) && e.list.map(&:code)==[355,0]
    end

    def current
      return nil unless $PokemonGlobal && $player && $bag
      r=@owner.call($PokemonGlobal)
      return nil unless r.is_a?(Hash) && r[:owner_id]==$player.id && r[:personal_id].is_a?(Integer)
      [$PokemonGlobal,$player,r[:personal_id],$bag]
    end

    def same?(now,prior)
      now && now[0].equal?(prior[0]) && now[1].equal?(prior[1]) &&
        now[2]==prior[2] && now[3].equal?(prior[3])
    end

    def available?
      r=@rail.call($PokemonGlobal)
      return false unless r && r[:schema]==1 && r[:owner]==$player.id &&
        r[:starter]==current&.[](2) && r[:out].is_a?(Integer) && r[:back].is_a?(Integer)
      r[:out]>0 && r[:out]==r[:back]+1 # Genuine outbound rider on this save.
    end
  end
  private_constant :Context
end
