# First Budew Drop check-in: two single battles, then Hop as a genuine
# partner. No global roster change, artificial win, warp, time or save write.
module BlueGalarBudewFirstNight
  KEY=:@blue_galar_budew_first_night_v1
  PINS={}.freeze
  CAST=[:lore,:yell_a,:yell_b,:yell_multi,:marnie,:desk].freeze
  STAGE=[:arrival,:briefed,:single_a,:single_b,:multi,:reconciled,:rested].freeze
  YELL_A=:BLUE_GALAR_BUDEW_YELL_A
  YELL_B=:BLUE_GALAR_BUDEW_YELL_B
  HOP=:BLUE_GALAR_BUDEW_HOP_ALLY
  HOP_VARIANT={GROOKEY:0,SCORBUNNY:1,SOBBLE:2}.freeze
  LEVELS={
    [YELL_A,"Recruta",0]=>[[:ZIGZAGOON,9,1]], [YELL_B,"Recruta",0]=>[[:NICKIT,9,0]],
    [YELL_A,"Recruta",1]=>[[:ZIGZAGOON,9,1]], [YELL_B,"Recruta",1]=>[[:NICKIT,9,0]]
  }.transform_values{|a|a.map(&:freeze).freeze}.freeze
  HOP_LEVELS={0=>:SOBBLE,1=>:GROOKEY,2=>:SCORBUNNY}.transform_values do |foe|
    [[:WOOLOO,10,0],[:ROOKIDEE,11,0],[foe,12,0]].map(&:freeze).freeze
  end.freeze

  def self.activate!(revision:,**opts)
    raise ArgumentError,"unapproved Budew actor/map cohort" unless !@visit && PINS.key?(revision)
    @visit=Visit.new(PINS.fetch(revision),**opts)
    EventHandlers.add(:on_start_battle,:blue_galar_budew_first_night,proc { @visit&.on_start })
    EventHandlers.add(:on_end_battle,:blue_galar_budew_first_night,proc { |result,can_lose| @visit&.on_end(result,can_lose) })
    @visit
  end

  def self.active
    @visit
  end

  class Visit
    def initialize(pin,contact:,starter:,registration:,at_hotel:)
      unless pin.is_a?(String)&&pin.match?(/\A[a-f0-9]{64}\z/) &&
        [contact,starter,registration,at_hotel].all?{|fn|fn.is_a?(Proc)}
        raise ArgumentError,"incorrect Budew source lock"
      end
      @pin=pin.dup.freeze
      @contact,@starter,@registration,@at_hotel=contact,starter,registration,at_hotel
    end

    def rested?(meta)
      o=owner
      return false unless o && o[0].equal?(meta)
      r=state(o)
      !!(r && r[:step]==:rested)
    end

    def interact(action,i)
      return false if @busy || !CAST.include?(action) || !native_contact?(action,i)
      o=owner
      return false unless o
      r=state(o)
      return false unless r
      @busy=true
      k=r[:step]
      case action
      when :lore
        return false unless k==:arrival
        pbMessage("Sonia: A estátua lembra os heróis que protegeram Galar durante o Dia Mais Sombrio.")
        advance(o,r,:briefed,action,i)
      when :yell_a
        return false unless k==:briefed
        fight(o,r,action,i,[[YELL_A,"Recruta",0]],:single_a)
      when :yell_b
        return false unless k==:single_a
        fight(o,r,action,i,[[YELL_B,"Recruta",0]],:single_b)
      when :yell_multi
        return false unless k==:single_b
        fight(o,r,action,i,[[YELL_A,"Recruta",1],[YELL_B,"Recruta",1]],:multi)
      when :marnie
        return false unless k==:multi
        pbMessage("Marnie: Desculpa a confusão. Podem deixar os outros desafiantes chegarem à recepção.")
        advance(o,r,:reconciled,action,i)
      when :desk
        return false unless k==:reconciled
        return false unless pbConfirmMessage("Fazer o check-in e descansar até a cerimônia?")
        return false unless same?(o,r,action,i)
        who=o[1]
        party=who.party.dup
        party.each(&:heal)
        return false unless same?(o,r,action,i) && party.length==who.party.length &&
          party.zip(who.party).all?{|a,b|a.equal?(b)}
        advance(o,r,:rested,action,i)
      end
    ensure
      @busy=false if r
    end

    def on_start
      f=@fighting
      return unless f
      f[:starts]+=1
      f[:invalid]=true unless same?(f[:owner],f[:state],f[:action],f[:interpreter],battle:true)
    end

    def on_end(result,can_lose=nil)
      f=@fighting
      return unless f
      f[:ends]+=1
      f[:result]=result
      f[:can_lose]=can_lose
      # The stock loss handler may already have queued/started blackout.
      # A loss cannot advance the story, but still keep its genuine witness.
      valid=result==1 ? same?(f[:owner],f[:state],f[:action],f[:interpreter],battle:true) : same_owner_state?(f[:owner],f[:state])
      f[:invalid]=true unless valid
      f[:ended_at]=[$game_map.map_id,$game_player.x,$game_player.y] if $game_map && $game_player
    end

    def last_attempt
      @last_attempt
    end

    private

    def same_owner_state?(o,r)
      who=owner
      who && who[0].equal?(o[0]) && who[1].equal?(o[1]) && who[2,3]==o[2,3] && state(who)==r
    end

    def owner
      return nil unless $PokemonGlobal && $player
      raw=@starter.call($PokemonGlobal)
      return nil unless raw.is_a?(Hash) && raw[:owner_id]==$player.id && raw[:personal_id].is_a?(Integer) &&
        HOP_VARIANT.key?(raw[:species])
      tag=@registration.call($PokemonGlobal)
      return nil unless tag.is_a?(String) && tag.match?(/\A\d{3}\z/)
      [$PokemonGlobal,$player,raw[:personal_id],raw[:species],tag].freeze
    end

    def state(who)
      base={schema:1,owner:who[1].id,starter:who[2],jersey:who[4],step: :arrival}.freeze
      return @at_hotel.call(who[0])==true ? base : nil unless who[0].instance_variable_defined?(KEY)
      r=who[0].instance_variable_get(KEY)
      return nil unless r.is_a?(Hash) && r.keys.sort==base.keys.sort &&
        r.values_at(:schema,:owner,:starter,:jersey)==base.values_at(:schema,:owner,:starter,:jersey) &&
        STAGE.include?(r[:step])
      r
    end

    def native_contact?(action,i,battle:false)
      $game_system && i && i.equal?($game_system.map_interpreter) && i.running? &&
        $game_temp && (battle || !$game_temp.in_battle) && !$game_temp.player_transferring &&
        @contact.call(action,i,@pin)==true
    end

    def same?(o,r,a,i,battle:false)
      now=owner
      now && now[0].equal?(o[0]) && now[1].equal?(o[1]) && now[2,3]==o[2,3] &&
        state(now)==r && native_contact?(a,i,battle:battle)
    end

    def advance(o,r,next_stage,a,i)
      return false unless same?(o,r,a,i)
      o[0].instance_variable_set(KEY,r.merge(step:next_stage).freeze)
      true
    end

    def validate_data(rows)
      rows.all? do |key|
        t=GameData::Trainer.try_get(*key)
        t && t.pokemon.map{|p|[p[:species],p[:level],p[:form].to_i]}==LEVELS.fetch(key)
      end
    end

    def fight(o,r,a,i,rows,next_step)
      multi=rows.length==2
      meta=o[0]
      return false unless !@fighting && meta.partner.nil? && same?(o,r,a,i) && validate_data(rows) &&
         !$game_temp.waiting_trainer && $game_temp.battle_rules.empty?
      offer=multi ? "Hop: Vamos enfrentar os dois juntos?" : "Enfrentar o recruta da Team Yell?"
      return false unless pbConfirmMessage(offer.dup) && same?(o,r,a,i)
      slot=HOP_VARIANT.fetch(o[3])
      prior=meta.partner
      @last_attempt=nil
      started=false
      begin
        if multi
          # Native Hop restores the player's current party, then owns a
          # separate stock partner roster for this double alone.
          party=o[1].party.dup
          pbMessage("Hop: Vamos juntos! Primeiro vou curar sua equipe.")
          return false unless same?(o,r,a,i) && party.length==o[1].party.length &&
            party.zip(o[1].party).all?{|x,y|x.equal?(y)}
          party.each(&:heal)
          pbRegisterPartner(HOP,"Hop",slot)
          actual=meta.partner
          return false unless actual && actual[0]==HOP && actual[1]=="Hop" &&
            actual[3].map{|m|[m.species,m.level,m.form]}==HOP_LEVELS.fetch(slot) &&
            actual[3].none?{|m|party.any?{|p|p.equal?(m)}} && same?(o,r,a,i)
          setBattleRule("2v2")
        end
        setBattleRule("cannotRun","outcomeVar",0)
        @fighting={owner:o,state:r,action:a,interpreter:i,starts:0,ends:0,result:nil,invalid:false}
        started=true
        win=TrainerBattle.start(*rows)
        f=@fighting
        # A stock debug-skip or merely returning true has no battle receipt.
        if f && !f[:invalid] && f.values_at(:starts,:ends)==[1,1] && [1,2,5].include?(f[:result]) &&
          win==(f[:result]==1) && same_owner_state?(o,r)
          @last_attempt={stage:r[:step],actor:a,owner:o[1].id,jersey:o[4],stock_outcome:f[:result],
            stock_can_lose:f[:can_lose],observed_at_end:f[:ended_at]}.freeze
        end
        return false unless win==true && f && !f[:invalid] && f.values_at(:starts,:ends,:result)==[1,1,1]
      ensure
        @fighting=nil if started
        meta.partner=prior if multi
        $game_temp.clear_battle_rules if $game_temp
      end
      advance(o,r,next_step,a,i)
    end
  end
  private_constant :Visit
end
