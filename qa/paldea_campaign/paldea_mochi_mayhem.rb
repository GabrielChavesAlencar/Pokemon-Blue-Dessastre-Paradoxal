# Offline-only, unmounted Mochi Mayhem. This optional quest does not set either DLC ending.
module PaldeaMochiMayhem
  KEY="paldea.story.mochi_mayhem.v1".freeze
  BERRY=:MYTHICALPECHABERRY
  EMPTY={next:0,caught:nil}.freeze
  # These are owning maps, not a claim that each storefront/interior has been authored.
  OWNERS={gift:[8031],peachys:[8063],letter:[8027],departure:[8002],
    reunion:[8063],remote:[8063],shige_aya:[8063],yukito_hideko:[8073,8074],
    arven_penny:[8063],nemona:[8075],pecharunt:[8075],capture:[8075],farewell:[8063]
  }.transform_values(&:freeze).freeze
  ORDER=OWNERS.keys.freeze
  TRAINERS=[:shige_aya,:yukito_hideko,:arven_penny,:nemona].freeze
  FIGHTS=(TRAINERS+[:pecharunt]).freeze
  LEVEL=88
  MOVES=[:NASTYPLOT,:TOXIC,:MALIGNANTCHAIN,:SHADOWBALL].freeze
  MS=:PECHARUNT
  SOCIAL=[:nemona,:arven,:penny].freeze

  def self.store; PaldeaBlueberryEliteLeague::A; end
  def self.snapshot(g); store.current_state(g); end
  def self.state(g)
    s=snapshot(g).fetch(KEY,EMPTY)
    return nil unless s.is_a?(Hash) && s.keys.sort==EMPTY.keys.sort &&
      s[:next].is_a?(Integer) && s[:next].between?(0,ORDER.length)
    required=s[:next]>ORDER.index(:capture)
    return nil unless required ? s[:caught].is_a?(Integer) && s[:caught].between?(0,0xffffffff) : s[:caught].nil?
    s
  end

  def self.eligible?(g)
    return false unless g && defined?(PaldeaAcademyAceTournament) &&
      PaldeaAcademyAceTournament.respond_to?(:mochi_prerequisite?) &&
      defined?(PaldeaExpansionGate) && defined?(PaldeaKitakamiEnding) && defined?(PaldeaIndigoUnderdepths)
    return false unless PaldeaExpansionGate.base_ending?(g)==true &&
      PaldeaExpansionGate.kitakami_ending?(g)==true && PaldeaExpansionGate.blueberry_ending?(g)==true &&
      PaldeaAcademyAceTournament.mochi_prerequisite?(g)==true
    teal=PaldeaKitakamiEnding.state(g)
    indigo=PaldeaIndigoUnderdepths.state(g)
    teal[:step]==:ended && teal[:personal_id].is_a?(Integer) &&
      indigo[:step]==:ended && indigo[:caught].is_a?(Integer)
  rescue ArgumentError,KeyError,TypeError
    false
  end

  def self.at?(kind,ctx)
    bindings=defined?(BLUE_PALDEA_MOCHI_BINDINGS) ? BLUE_PALDEA_MOCHI_BINDINGS : nil
    row=bindings && bindings[kind]
    return false unless row.is_a?(Array) && row.length==4
    mid,id,xy,label=row
    map,actor,actual,hero,still=ctx.values_at(:map,:event,:id,:hero,:still_here)
    return false unless map && actor && hero && still && OWNERS.fetch(kind,[]).include?(mid) &&
      id.is_a?(Integer) && id>0 && actual==id &&
      xy.is_a?(Array) && xy.length==2 && xy.all? { |p| p.is_a?(Integer) && p>=0 } &&
      label.is_a?(String) && label.start_with?("Paldea: Mochi ") &&
      [hero.x,hero.y]==xy && map.map_id==mid &&
      PaldeaBlueberryEliteLeague::C::F.owner?(map,actor,id,label)
    still.call==true
  end

  def self.commit(g,before,s,personal_id=s[:caught])
    return false unless snapshot(g)==before
    g.instance_variable_set(store::STORE,before.merge(KEY=>{next:s[:next]+1,caught:personal_id}.freeze).freeze)
    true
  end
  private_class_method :commit

  def self.change(kind,ctx)
    return :wrong_owner unless at?(kind,ctx)
    g=ctx.fetch(:global,nil)
    return :locked unless eligible?(g)
    current=state(g)
    return :locked unless current && ORDER[current[:next]]==kind
    return :busy if @busy
    before=snapshot(g)
    fresh=-> { at?(kind,ctx) && snapshot(g)==before && eligible?(g) }
    @busy=true
    begin
      yield g,current,before,fresh
    ensure
      @busy=false
    end
  end
  private_class_method :change

  def self.scene(kind,ctx,present:,key_item:)
    return :wrong_owner if FIGHTS.include?(kind) || kind==:capture
    change(kind,ctx) do |g,s,before,fresh|
      bag=ctx[:bag]
      key_scene=[:gift,:peachys].include?(kind)
      return :missing_item_data if key_scene && (!bag || key_item.call(BERRY)!=true)
      old=bag.quantity(BERRY) if key_scene
      return :item_conflict if kind==:gift && old!=0
      return :missing_berry if kind==:peachys && old!=1
      return :cancelled unless present.call(kind)==true
      return :stale unless fresh.call && (!key_scene || bag.quantity(BERRY)==old)
      if kind==:gift
        return :pocket_full unless bag.add(BERRY,1) && bag.quantity(BERRY)==1
      elsif kind==:peachys
        return :unfinished unless bag.remove(BERRY,1) && bag.quantity(BERRY)==0
      end
      return kind if commit(g,before,s)
      bag.remove(BERRY,1) if kind==:gift && bag.quantity(BERRY)==1
      bag.add(BERRY,1) if kind==:peachys && bag.quantity(BERRY)==0
      :unfinished
    end
  end

  def self.fight(kind,ctx,player:,battle:)
    return :wrong_owner unless FIGHTS.include?(kind)
    change(kind,ctx) do |g,s,before,fresh|
      return :need_party unless player && player.party.any?(&:able?)
      result=battle.call(kind,ctx)
      return :stale unless fresh.call
      return :lost if [2,5].include?(result)
      return :unfinished unless result==1 && commit(g,before,s)
      :won
    end
  end

  def self.exact_mon?(mon)
    mon.species==MS && mon.form==0 && mon.level==LEVEL && mon.gender==2 && !mon.shiny? &&
      mon.ability_id==:POISONPUPPETEER && mon.nature_id==:TIMID && mon.tera_type==:POISON &&
      mon.moves.map(&:id)==MOVES && mon.item_id.nil?
  end

  def self.capture(ctx,owned:,catch_mon:)
    change(:capture,ctx) do |g,s,before,fresh|
      prior=owned.call
      return :unfinished unless prior.is_a?(Array)
      return :already_owned if prior.any? { |mon| mon.species==MS }
      accepted=catch_mon.call(fresh)
      return :cancelled if accepted==:cancelled
      return :unfinished unless accepted.is_a?(Integer) && fresh.call
      found=owned.call
      return :unfinished unless found.is_a?(Array) && found.count { |mon| mon.personalID==accepted &&
        !prior.any? { |old| old.personalID==accepted } && exact_mon?(mon) }==1
      commit(g,before,s,accepted) ? :captured : :unfinished
    end
  end

  def self.coach_available?(global,who)
    eligible?(global) && SOCIAL.include?(who) && state(global)&.fetch(:next)==ORDER.length
  end
end
