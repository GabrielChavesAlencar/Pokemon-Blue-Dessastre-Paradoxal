# Area Zero Underdepths story contract. Real route bindings and raid presentation
# are intentionally absent here; a stock single wild battle is not the Stellar finale.
module PaldeaIndigoUnderdepths
  P=PaldeaBlueberryEliteLeague
  A=P::A
  KEY="paldea.story.indigo_disk.underdepths.v1".freeze
  ENDING="paldea.story.indigo_disk.ending.v1".freeze
  DISK=:INDIGODISK
  MAPS={briar:8091,geeta:8091,elevator:8056,return_to_lab:8057,
        glimmora:8057,noivern:8057,paradox:8057,garganacl:8057,
        kieran:8057,stellar:8057,capture:8057,epilogue:8081}.freeze
  BLOCKERS=[:glimmora,:noivern,:paradox,:garganacl].freeze
  PROFILES={
    glimmora:[:GLIMMORA,78,:STELLAR].freeze,
    noivern:[:NOIVERN,78,:STELLAR].freeze,
    Scarlet:[:SANDYSHOCKS,79,:STELLAR].freeze,
    Violet:[:IRONTHORNS,79,:STELLAR].freeze,
    garganacl:[:GARGANACL,80,:STELLAR].freeze,
    kieran:[:TERAPAGOS,85,1,:TERASHELL,[:ZENHEADBUTT,:EARTHPOWER,:WATERPULSE].freeze,2].freeze,
    stellar:[:TERAPAGOS,85,2,:TERAFORMZERO,[:TERASTARSTORM,:ZENHEADBUTT,:EARTHPOWER,:WATERPULSE].freeze,4].freeze
  }.freeze
  PARTS=[[:NORMAL,:carmine,27].freeze,[:PSYCHIC,nil,27].freeze,[:WATER,:kieran,27].freeze].freeze
  STAGES=[:absent,:briefed,:disk,:exploring,:stellar_won,:captured,:ended].freeze
  EMPTY={step: :absent,blocks:0,edition:nil,caught:nil}.freeze

  def self.state(global)
    s=A.current_state(global).fetch(KEY,EMPTY)
    valid=s.is_a?(Hash) && s.keys.sort==EMPTY.keys.sort && STAGES.include?(s[:step]) &&
      s[:blocks].is_a?(Integer) && s[:blocks].between?(0,BLOCKERS.length) &&
      ([:absent,:briefed,:disk].include?(s[:step]) ? s[:edition].nil? && s[:blocks]==0 : [:Scarlet,:Violet].include?(s[:edition])) &&
      ([:stellar_won,:captured,:ended].include?(s[:step]) ? s[:blocks]==BLOCKERS.length : true) &&
      ([:captured,:ended].include?(s[:step]) ? s[:caught].is_a?(Integer) : s[:caught].nil?)
    raise ArgumentError,"Invalid Indigo Disk expedition receipt" unless valid
    s
  end

  def self.install_bindings!(incoming)
    rows=@physical || {}.freeze
    incoming.each do |kind,(mid,xy,label)|
      unless MAPS[kind]==mid && xy.is_a?(Array) && xy.length==2 && xy.all? { |p| p.is_a?(Integer) && p>=0 } &&
        label.is_a?(String) && !label.empty? && (!rows[kind] || rows[kind]==[mid,xy,label])
        raise ArgumentError,"Unrecognized or duplicate Indigo binding"
      end
    end
    @physical=rows.merge(incoming.transform_values { |m,p,n| [m,p.dup.freeze,n.dup.freeze].freeze }).freeze
  end

  def self.at?(kind,ctx)
    rows=defined?(BLUE_PALDEA_BB_UNDERDEPTHS) ? BLUE_PALDEA_BB_UNDERDEPTHS : {}
    physical=@physical && @physical[kind]
    return false if physical && rows[kind] && physical!=rows[kind]
    row=physical || rows[kind]
    map,event,id,hero,still_here=ctx.values_at(:map,:event,:id,:hero,:still_here)
    return false unless row && map && hero && still_here && still_here.call
    mid,xy,label=row
    MAPS[kind]==mid && map.map_id==mid && [hero.x,hero.y]==xy && P::C::F.owner?(map,event,id,label)
  end

  def self.write(global,before,s,ending=false)
    return false unless A.current_state(global)==before
    row=before.merge(KEY=>s.freeze)
    row[ENDING]=true if ending
    global.instance_variable_set(A::STORE,row.freeze)
    true
  end
  private_class_method :write

  def self.step(kind,ctx,edition:nil,present:,item_ok:->(_) {false})
    return :wrong_owner unless at?(kind,ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless P.champion?(g,bag)
    s=state(g)
    from,to=({briar:[:absent,:briefed],geeta:[:briefed,:disk],elevator:[:disk,:exploring],
              epilogue:[:captured,:ended]})[kind]
    return :locked unless from && s[:step]==from
    return :locked if kind==:elevator && (![:Scarlet,:Violet].include?(edition) || bag.quantity(DISK)<1)
    return :missing_asset if kind==:geeta && !item_ok.call(DISK)
    before=A.current_state(g)
    return :declined unless present.call==true
    return :stale unless at?(kind,ctx) && P.champion?(g,bag) && A.current_state(g)==before
    if kind==:geeta
      old=bag.quantity(DISK)
      return :pocket_full unless old.zero? ? bag.add(DISK,1) : true
      return :unfinished unless bag.quantity(DISK)==(old.zero? ? 1 : old)
    end
    row=s.merge(step:to)
    row[:edition]=edition if kind==:elevator
    if write(g,before,row,kind==:epilogue)
      return to
    end
    bag.remove(DISK,1) if kind==:geeta && old.zero? && bag.quantity(DISK)==1
    :unfinished
  end

  def self.barrier_open?(kind,g)
    idx=BLOCKERS.index(kind)
    idx && state(g)[:blocks]>idx
  end

  def self.blocker(kind,ctx,player:,battle:)
    return :wrong_owner unless BLOCKERS.include?(kind) && at?(kind,ctx)
    g,bag=ctx.values_at(:global,:bag)
    s=state(g)
    return :locked unless P.champion?(g,bag) && s[:step]==:exploring
    return :already if barrier_open?(kind,g)
    return :locked unless BLOCKERS[s[:blocks]]==kind
    return :need_party unless player && player.party.any?(&:able?)
    return :busy if @busy
    before=A.current_state(g)
    @busy=true
    begin
      profile=PROFILES.fetch(kind==:paradox ? s[:edition] : kind)
      outcome=battle.call(kind,profile)
      return :stale unless at?(kind,ctx) && A.current_state(g)==before
      return :lost if outcome==2
      return :unfinished unless outcome==1 && write(g,before,s.merge(blocks:s[:blocks]+1))
      :cleared
    ensure
      @busy=false
    end
  end

  # The two fights are one sequence with no healing or party menu inserted.
  # A Stellar loss records nothing, so a retry starts with Kieran's duel.
  def self.finale(duel_ctx,raid_ctx,player:,duel:,raid:)
    return :wrong_owner unless at?(:kieran,duel_ctx) && at?(:stellar,raid_ctx)
    g,bag=duel_ctx.values_at(:global,:bag)
    return :wrong_owner unless raid_ctx[:global].equal?(g) && raid_ctx[:bag].equal?(bag)
    s=state(g)
    return :locked unless P.champion?(g,bag) && s[:step]==:exploring && s[:blocks]==BLOCKERS.length
    return :need_party unless player && player.party.any?(&:able?)
    return :busy if @busy
    before=A.current_state(g)
    @busy=true
    begin
      outcome=duel.call(PROFILES.fetch(:kieran))
      return :stale unless at?(:kieran,duel_ctx) && at?(:stellar,raid_ctx) && A.current_state(g)==before
      return :lost if outcome==2
      return :unfinished unless outcome==1 && player.party.any?(&:able?)
      outcome=raid.call(PROFILES.fetch(:stellar),PARTS)
      return :stale unless at?(:stellar,raid_ctx) && A.current_state(g)==before
      return :lost if outcome==2
      return :unfinished unless outcome==1 && write(g,before,s.merge(step: :stellar_won))
      :stellar_won
    ensure
      @busy=false
    end
  end

  def self.capture(ctx,owned:,catch_mon:)
    return :wrong_owner unless at?(:capture,ctx)
    g,bag=ctx.values_at(:global,:bag)
    s=state(g)
    return :locked unless P.champion?(g,bag) && s[:step]==:stellar_won
    return :busy if @busy
    before=A.current_state(g)
    @busy=true
    begin
      prior=owned.call
      return :unfinished unless prior.is_a?(Array)
      return :already_owned if prior.any? { |mon| mon.species==:TERAPAGOS }
      outcome=catch_mon.call(:TERAPAGOS,85)
      return :unfinished unless outcome.is_a?(Integer) && at?(:capture,ctx) && A.current_state(g)==before
      acquired=owned.call.find { |mon| mon.species==:TERAPAGOS && mon.personalID==outcome &&
        mon.form==0 && mon.level==85 && !mon.shiny? }
      return :unfinished unless acquired && write(g,before,s.merge(step: :captured,caught:outcome))
      :captured
    ensure
      @busy=false
    end
  end
end
