# Cascarrafa/Porto Marinada story state and the in-game Wakame gym test.
# This module owns no general shop, wallet, real-money or game-wide currency hooks.
module PaldeaKofuTest
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  KEY="paldea.cascarrafa.kofu.quest.v1".freeze
  BUDGET=50_000
  OPENING=10_000
  OPPONENTS={old: [5_000,25_000].freeze,young: [10_000,40_000].freeze}.freeze
  MAPS={desk: [8006,"Paldea: Kofu's forgotten wallet [QA]"].freeze,
        guard: [8007,"Paldea: Kofu's market apprentice [QA]"].freeze,
        kofu: [8007,"Paldea: give Kofu his wallet [QA]"].freeze,
        auction: [8007,"Paldea: Hoenn wakame auction [QA]"].freeze}.freeze
  STAGES=[:carrying_wallet,:guard_defeated,:auction_ready,:auction_won].freeze

  def self.state(global)
    x=A.current_state(global)[KEY]
    valid=x.nil? || x.is_a?(Hash) && x.keys.sort==[:paid,:stage] && STAGES.include?(x[:stage]) &&
      (x[:stage]==:auction_won ? (OPENING..BUDGET).cover?(x[:paid]) : x[:paid].nil?)
    raise ArgumentError,"Unrecognized Kofu test state" unless valid
    x
  end

  def self.ready_for_gym?(global)
    H.briefed?(global) && state(global)&.fetch(:stage)==:auction_won
  end

  def self.write(global,prior,stage,paid=nil)
    return false unless A.current_state(global)==prior
    global.instance_variable_set(A::STORE,prior.merge(KEY=>{stage:stage,paid:paid}.freeze).freeze)
    true
  end

  # In-game bid choices only; the isolated escrow is never added to the bag
  # or player's balance before a winning settlement.
  def self.open_auction
    {price:0,leader:nil,rivals:[:old,:young].freeze,trace:[].freeze}.freeze
  end

  def self.choices(game)
    return [OPENING,OPENING+5_000] if game.fetch(:price)==0
    [game.fetch(:price)+5_000,game.fetch(:price)+10_000].select { |n| n<=BUDGET }
  end

  def self.offer(game,value)
    raise ArgumentError,"Unexpected market state" if game[:leader]==:player || game[:rivals].empty?
    raise ArgumentError,"Invalid bid for available escrow" unless choices(game).include?(value)
    price=value
    leader=:player
    trace=game[:trace]+[[:player,value].freeze]
    left=game[:rivals].dup
    left.dup.each do |rival|
      raise ArgumentError,"Unregistered rival" unless OPPONENTS.key?(rival)
      increment,cap=OPPONENTS.fetch(rival)
      bid=price+increment
      if bid<=cap
        price=bid
        leader=rival
        trace<<[rival,bid].freeze
      else
        left.delete(rival)
      end
    end
    {price:price,leader:leader,rivals:left.freeze,trace:trace.freeze}.freeze
  end

  def self.simulate(selections)
    game=open_auction
    selections.each do |index|
      return nil unless [0,1].include?(index) && !game[:rivals].empty?
      bid=choices(game)[index]
      return nil unless bid
      game=offer(game,bid)
    end
    game[:leader]==:player && game[:rivals].empty? ? game[:price] : nil
  end

  def self.do_step(global:,map:,event:,id:,step:,battle:,choose:,reset:)
    spec=MAPS[step]
    return :wrong_owner unless spec && map && map.map_id==spec[0] && F.owner?(map,event,id,spec[1])
    return :briefing_required unless H.briefed?(global)
    current=state(global)&.fetch(:stage)
    expectation={desk:nil,guard: :carrying_wallet,kofu: :guard_defeated,auction: :auction_ready}
    return :already_done if current==:auction_won || step==:desk && current
    return :earlier_phase_required unless current==expectation.fetch(step)
    return :busy if @busy
    @busy=true
    begin
      before=A.current_state(global)
      paid=nil
      target=case step
      when :desk then :carrying_wallet
      when :guard
        answer=battle.call
        if answer==2 && A.current_state(global)==before
          reset.call
          return :lost_retry
        end
        return :unfinished unless answer==1
        :guard_defeated
      when :kofu then :auction_ready
      when :auction
        game=open_auction
        4.times do
          legal=choices(game)
          move=choose.call(game,legal)
          return :auction_deferred unless move.is_a?(Integer) && move>=0 && move<legal.length
          game=offer(game,legal[move])
          break if game[:leader]==:player && game[:rivals].empty?
        end
        return :unfinished unless game[:leader]==:player && game[:rivals].empty?
        paid=game[:price]
        :auction_won
      end
      write(global,before,target,paid) ? target : :unfinished
    ensure
      @busy=false
    end
  end
end
