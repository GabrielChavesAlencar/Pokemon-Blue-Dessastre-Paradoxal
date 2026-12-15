# Source-only; the caller must derive trial event positions and flight courses from signed native maps.
module PaldeaBlueberryEliteTrials
  L=PaldeaBlueberryEliteLeague
  A=L::A
  C=L::C
  KEY="paldea.story.indigo_disk.elite_trials.v1".freeze
  TRIALS={crispin:8082,amarys:8084,drayton:8085}.freeze
  FEE={crispin:50,amarys:50,drayton:0}.freeze
  EMPTY={paid:[].freeze,cleared:[].freeze,students:[].freeze,food:{}.freeze,traded:[].freeze}.freeze
  RECIPE={onion:1,mustard:1,chili_sauce:1,jalapeno:2,chorizo:1}.freeze
  STUDENTS=[:winter,:craig,:ray].freeze
  ENEMIES={winter:[[:DEWGONG,0,68].freeze,[:SANDSLASH,1,68].freeze].freeze,
           craig:[[:RAMPARDOS,0,68].freeze,[:BASTIODON,0,68].freeze].freeze,
           ray:[[:ZEBSTRIKA,0,68].freeze,[:MAGNEZONE,0,68].freeze].freeze}.freeze
  TRADES={
    potato_battle:[{}, {potato_salad:1},true],
    mayo_battle:[{}, {mayo:1},true],
    question:[{mayo:1},{egg:1,vinegar:1,oil:1},false],
    potato_trade:[{potato_salad:1},{prosciutto:1,onion:1,cucumber:1},false],
    chili:[{}, {chili_sauce:1},false],
    egg_trade:[{egg:1},{chorizo:1},false],
    spicy_trade:[{prosciutto:1,oil:1},{jalapeno:1},false],
    vinegar_trade:[{vinegar:1},{mustard:1},false],
    extra_chili:[{}, {jalapeno:1},true]
  }.transform_values { |take,give,fight| [take.freeze,give.freeze,fight].freeze }.freeze
  INGREDIENTS=TRADES.values.flat_map { |take,give,_| take.keys+give.keys }.uniq.freeze

  def self.state(g)
    s=A.current_state(g).fetch(KEY,EMPTY)
    raise ArgumentError,"Invalid BB League trial receipt" unless s.is_a?(Hash) && s.keys.sort==EMPTY.keys.sort &&
      [:paid,:cleared].all? { |x| s[x].is_a?(Array) && s[x].uniq==s[x] && (s[x]-TRIALS.keys).empty? } &&
      (s[:cleared]-s[:paid]).empty? &&
      s[:students].is_a?(Array) && s[:students].uniq==s[:students] && (s[:students]-STUDENTS).empty? &&
      s[:food].is_a?(Hash) && (s[:food].keys-INGREDIENTS).empty? &&
      s[:food].values.all? { |n| n.is_a?(Integer) && n.positive? } &&
      s[:traded].is_a?(Array) && s[:traded].uniq==s[:traded] && (s[:traded]-TRADES.keys).empty?
    s
  end

  def self.at?(map_id,key,ctx)
    rows=defined?(BLUE_PALDEA_BB_TRIALS) ? BLUE_PALDEA_BB_TRIALS : {}
    row=rows[key]
    map,event,id,hero,here=ctx.values_at(:map,:event,:id,:hero,:still_here)
    return false unless row && map && hero && here && here.call
    m,xy,label=row
    m==map_id && map.map_id==m && [hero.x,hero.y]==xy && C::F.owner?(map,event,id,label)
  end

  def self.cleared?(kind,g,bag)
    L.member?(g,bag) && state(g)[:cleared].include?(kind)
  end

  def self.open?(kind,g,bag)
    L.member?(g,bag) && state(g)[:paid].include?(kind) && !state(g)[:cleared].include?(kind)
  end

  def self.save(g,before,row,extra={})
    return false unless A.current_state(g)==before
    g.instance_variable_set(A::STORE,before.merge(extra).merge(KEY=>row.freeze).freeze)
    true
  end
  private_class_method :save

  def self.enrol(kind,ctx,confirm:)
    return :wrong_owner unless TRIALS.key?(kind) && at?(TRIALS.fetch(kind),[kind,:reception],ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless L.member?(g,bag)
    old=state(g)
    return :already_paid if old[:paid].include?(kind)
    before=A.current_state(g)
    purse=C.state(g)
    fee=FEE.fetch(kind)
    return :not_enough_bp if purse[:bp]<fee
    return :declined unless confirm.call(fee)==true
    return :stale unless at?(TRIALS.fetch(kind),[kind,:reception],ctx) && L.member?(g,bag)
    return :stale unless save(g,before,old.merge(paid:(old[:paid]+[kind]).freeze),
                              C::STATE=>purse.merge(bp:purse[:bp]-fee).freeze)
    :enrolled
  end

  def self.trade(kind,ctx,option: :exchange,perform:)
    return :wrong_owner unless TRADES.key?(kind) && at?(8082,[:crispin,kind],ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless open?(:crispin,g,bag)
    old=state(g)
    return :already if old[:traded].include?(kind)
    return :wrong_option unless option==:exchange || (kind==:extra_chili && option==:pay)
    input,output,battle=TRADES.fetch(kind)
    return :insufficient unless input.all? { |i,n| old[:food].fetch(i,0)>=n }
    before=A.current_state(g)
    purse=C.state(g)
    return :not_enough_bp if option==:pay && purse[:bp]<50
    return :busy if @busy
    @busy=true
    begin
      result=perform.call(kind,option)
      return :unfinished unless result==(battle && option!=:pay ? 1 : true)
      return :stale unless at?(8082,[:crispin,kind],ctx) && open?(:crispin,g,bag)
      food=old[:food].dup
      input.each { |i,n| food[i]-=n; food.delete(i) if food[i].zero? }
      output.each { |i,n| food[i]=food.fetch(i,0)+n }
      extra=option==:pay ? {C::STATE=>purse.merge(bp:purse[:bp]-50).freeze} : {}
      return :stale unless save(g,before,old.merge(food:food.freeze,traded:(old[:traded]+[kind]).freeze),extra)
      :exchanged
    ensure
      @busy=false
    end
  end

  def self.sandwich(ctx,assemble:)
    return :wrong_owner unless at?(8082,[:crispin,:sandwich],ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless open?(:crispin,g,bag)
    old=state(g)
    before=A.current_state(g)
    selection=assemble.call(old[:food])
    return :cancelled if selection.nil?
    return :not_spicy unless selection==RECIPE && selection.all? { |i,n| old[:food].fetch(i,0)>=n }
    return :stale unless at?(8082,[:crispin,:sandwich],ctx) && open?(:crispin,g,bag)
    return :stale unless save(g,before,old.merge(food:{}.freeze,cleared:(old[:cleared]+[:crispin]).freeze))
    :cleared
  end

  # Sessions are intentionally volatile, not persisted mid-flight.
  # Every hoop and finish position must be witnessed by the signed-course adapter.
  def self.begin_flight(ctx,clock:,mounted:,course:)
    return :wrong_owner unless at?(8084,[:amarys,:flight_start],ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless open?(:amarys,g,bag)
    return :unavailable unless mounted.call && course.is_a?(Hash) && course[:hoops].is_a?(Array) &&
      course[:hoops].size>1 && course[:hoops].uniq==course[:hoops] &&
      course[:seconds].is_a?(Integer) && course[:seconds].positive? && !course[:hoops].include?(course[:finish])
    @flight={global:g,bag:bag,clock:clock,expires:clock.call+course[:seconds],
             hoops:course[:hoops].dup.freeze,finish:course[:finish],next:0}.freeze
    :started
  end

  def self.fly_through(ctx,checkpoint,mounted:,observed:)
    s=@flight
    return :locked unless s && ctx[:global].equal?(s[:global]) && ctx[:bag].equal?(s[:bag])
    if s[:clock].call>s[:expires] || !mounted.call || !open?(:amarys,s[:global],s[:bag])
      @flight=nil
      return :reset
    end
    return :wrong_owner unless at?(8084,[:amarys,checkpoint],ctx) && observed.call(checkpoint)==true
    if checkpoint==s[:finish] && s[:next]==s[:hoops].size
      before=A.current_state(s[:global])
      old=state(s[:global])
      @flight=nil
      return :stale unless save(s[:global],before,old.merge(cleared:(old[:cleared]+[:amarys]).freeze))
      return :cleared
    end
    return :out_of_order unless checkpoint==s[:hoops][s[:next]]
    @flight=s.merge(next:s[:next]+1).freeze
    :next
  end

  def self.school_duel(who,ctx,player:,caught_here:,battle:)
    return :wrong_owner unless STUDENTS.include?(who) && at?(8085,[:drayton,who],ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless open?(:drayton,g,bag)
    old=state(g)
    return :already if old[:students].include?(who)
    party=player && player.party
    return :need_terarium_team unless party && party.count(&:able?)>=2 &&
      party.all? { |p| caught_here.call(p)==true }
    before=A.current_state(g)
    return :busy if @busy
    @busy=true
    begin
      outcome=battle.call(who,ENEMIES.fetch(who))
      return :stale unless at?(8085,[:drayton,who],ctx) && open?(:drayton,g,bag) && A.current_state(g)==before
      return :lost if outcome==2
      return :unfinished unless outcome==1
      receipts=(old[:students]+[who]).freeze
      complete=(STUDENTS-receipts).empty?
      clear=complete ? (old[:cleared]+[:drayton]).freeze : old[:cleared]
      return :stale unless save(g,before,old.merge(students:receipts,cleared:clear))
      complete ? :cleared : :won
    ensure
      @busy=false
    end
  end
end
