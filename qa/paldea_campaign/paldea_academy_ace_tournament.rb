# Authoritative source-side receipts; no native event mount or schedule is provided.
module PaldeaAcademyAceTournament
  KEY="paldea.story.academy_ace.first.v1".freeze
  ACADEMY=8031
  COURTYARD=8002
  GYMS={katy:8003,brassius:8004,iono:8005,kofu:8006,larry:8009,ryme:8011,tulip:8010,grusha:8041}.freeze
  FIRST=[:arven,:jacq,:dendra,:geeta].freeze
  FULL=(1<<GYMS.size)-1
  PHASES=[:not_started,:inspection,:ready,:running,:won,:complete].freeze
  EMPTY={phase: :not_started,gyms:0,round:0,participated:false}.freeze
  ADMIN={briefing:[:not_started,:inspection],report:[:inspection,:ready],
    entry:[:ready,:running],ceremony:[:won,:complete]}.transform_values(&:freeze).freeze

  def self.storage; PaldeaBlueberryEliteLeague::A; end
  def self.snapshot(g); storage.current_state(g); end
  def self.unlocked?(g); g && PaldeaExpansionGate.base_ending?(g)==true; end
  def self.state(g)
    s=snapshot(g).fetch(KEY,EMPTY)
    return nil unless s.is_a?(Hash) && s.keys.sort==EMPTY.keys.sort && PHASES.include?(s[:phase]) &&
      s[:gyms].is_a?(Integer) && s[:gyms].between?(0,FULL) &&
      s[:round].is_a?(Integer) && s[:round].between?(0,FIRST.length) &&
      [true,false].include?(s[:participated])
    valid=case s[:phase]
    when :not_started then s==EMPTY
    when :inspection then s[:round]==0 && !s[:participated]
    when :ready then s[:gyms]==FULL && s[:round]==0
    when :running then s[:gyms]==FULL && s[:round]<FIRST.length && (s[:round]==0 || s[:participated])
    when :won,:complete then s[:gyms]==FULL && s[:round]==FIRST.length && s[:participated]
    end
    valid ? s : nil
  end

  def self.gym_credit?(g,gym)
    s=state(g)
    n=GYMS.keys.index(gym)
    !!(unlocked?(g) && s && n && s[:gyms][n]==1)
  end

  # Query only; neither loading a game nor displaying a menu grants a receipt.
  def self.participated?(g); !!(unlocked?(g) && state(g)&.fetch(:participated)); end
  def self.mochi_prerequisite?(g); !!(unlocked?(g) && state(g)&.fetch(:phase)==:complete); end

  def self.at?(kind,ctx)
    map,actor,id,hero,still=ctx.values_at(:map,:event,:id,:hero,:still_here)
    expected=GYMS[kind] || (ADMIN.key?(kind) ? ACADEMY : (COURTYARD if FIRST.include?(kind)))
    return false unless expected && map && actor && hero && still && still.call==true
    bindings=defined?(BLUE_PALDEA_ACADEMY_ACE_BINDINGS) ? BLUE_PALDEA_ACADEMY_ACE_BINDINGS : {}
    row=bindings[kind]
    return false unless row.is_a?(Array) && row.length==4
    mid,signed_id,xy,label=row
    mid==expected && map.map_id==mid && signed_id==id && id.is_a?(Integer) && id>0 &&
      xy.is_a?(Array) && xy.length==2 && xy.all? { |v| v.is_a?(Integer) && v>=0 } && [hero.x,hero.y]==xy &&
      label.is_a?(String) && label.start_with?("Paldea: Academy Ace ") &&
      PaldeaBlueberryEliteLeague::C::F.owner?(map,actor,id,label)
  end

  def self.write(g,before,body)
    return false unless snapshot(g)==before
    g.instance_variable_set(storage::STORE,before.merge(KEY=>body.freeze).freeze)
    true
  end

  def self.locked_action(kind,ctx)
    return :wrong_owner unless at?(kind,ctx)
    g=ctx[:global]
    return :locked unless unlocked?(g)
    s=state(g)
    return :locked unless s
    return :busy if @busy
    before=snapshot(g)
    now=-> { at?(kind,ctx) && unlocked?(g) && snapshot(g)==before }
    @busy=true
    begin
      yield g,s,before,now
    ensure
      @busy=false
    end
  end

  def self.dialogue(kind,ctx)
    from,to=ADMIN[kind]
    return :wrong_owner unless from
    locked_action(kind,ctx) do |g,s,before,now|
      return :locked unless s[:phase]==from && (kind!=:report || s[:gyms]==FULL)
      return :missing_scene unless defined?(PaldeaAcademyAceOwnedScenes) &&
        PaldeaAcademyAceOwnedScenes.respond_to?(:present)
      return :cancelled unless PaldeaAcademyAceOwnedScenes.present(kind,ctx)==true
      return :stale unless now.call
      write(g,before,s.merge(phase:to)) ? to : :unfinished
    end
  end

  def self.battle(kind,ctx,player)
    locked_action(kind,ctx) do |g,s,before,now|
      at_gym=GYMS.key?(kind)
      if at_gym
        return :locked unless s[:phase]==:inspection
        return :already if gym_credit?(g,kind)
      else
        return :locked unless s[:phase]==:running && FIRST[s[:round]]==kind
      end
      return :need_party unless player && player.party.count(&:able?)>=(kind==:ryme ? 2 : 1)
      result=PaldeaAcademyAceNativeBattle.run(kind,ctx)
      return :stale unless now.call
      if [2,5].include?(result)
        return :lost if at_gym
        return write(g,before,s.merge(phase: :ready,round:0,participated:true)) ? :lost : :unfinished
      end
      return :unfinished unless result==1
      if at_gym
        updated=s.merge(gyms:s[:gyms] | (1<<GYMS.keys.index(kind)))
      else
        round=s[:round]+1
        updated=s.merge(round:round,phase:(round==FIRST.length ? :won : :running),participated:true)
      end
      write(g,before,updated) ? :won : :unfinished
    end
  end
  private_class_method :write,:locked_action,:dialogue,:battle

  def self.use(id,actor,kind)
    return :wrong_owner unless ADMIN.key?(kind) || GYMS.key?(kind) || FIRST.include?(kind)
    ctx=PaldeaBlueberryEliteLeague::C.live(id,actor)
    return dialogue(kind,ctx) if ADMIN.key?(kind)
    battle(kind,ctx,$player)
  end
end
