# Expand the Android exact-roster hook only for positively registered finale
# owners. Missing official media keeps a category closed, never another cue.
module PaldeaAndroidEndgameScope
  KEY={
    8033=>{PALDEA_QA_LEAGUE_RIKA: :elite,PALDEA_QA_LEAGUE_POPPY: :elite,
           PALDEA_QA_LEAGUE_LARRY: :elite,PALDEA_QA_LEAGUE_HASSEL: :elite,
           PALDEA_QA_LEAGUE_GEETA: :geeta}.freeze,
    8002=>{PALDEA_QA_LEAGUE_NEMONA: :nemona}.freeze,
    8056=>{PALDEA_QA_ZERO_SADA: :professor,PALDEA_QA_ZERO_TURO: :professor}.freeze
  }.freeze
  REQUIRED={league:[:elite,:geeta,:nemona].freeze,zero:[:professor,:guardian].freeze,star:%i[star_grunt star_boss clavell penny].freeze}.freeze
  PROTOCOL=:paldea_android_protocol_phase
  def self.owned_category(type)
    mid=$game_map&.map_id
    key=KEY.fetch(mid,{}).fetch(type,nil)
    return nil unless key && @ready&.key?(key)
    if mid==8002
      return nil unless BluePocoPaldeaNative.active?(mid) && @admit.call(:nemona,mid)
    else
      return nil unless PaldeaIntegrated.approved?(mid) && @admit.call(key,mid)
    end
    key==:professor && Thread.current[PROTOCOL] ? :guardian : key
  end

  def self.guardian(trainer)
    if PaldeaRecursosFinais.owner?(trainer.trainer_type)
      return PaldeaAndroidGymDuel.play(trainer) { yield }
    end
    return nil unless @ready&.key?(:guardian) && $game_map&.map_id==8056 &&
      owned_category(trainer.trainer_type)==:professor && !Thread.current[PROTOCOL]
    begin
      Thread.current[PROTOCOL]=true
      PaldeaAndroidGymDuel.play(trainer) { yield }
    ensure
      Thread.current[PROTOCOL]=nil
    end
  end

  def self.cue(key,victory)
    return RPG::AudioFile.new("",0,100) unless @ready && @ready.key?(key)
    table=@ready.fetch(key)
    scoped=table[victory ? :victory : :battle]
    return nil unless scoped
    saved=victory ? $PokemonGlobal&.nextBattleVictoryBGM : $PokemonGlobal&.nextBattleBGM
    return saved.clone if saved
    # Recheck identity metadata and mute on a revision mismatch. A different
    # track must never silently play for an accepted finale scope.
    path="Audio/BGM/#{scoped[:name]}"
    st=File.stat(path)
    return RPG::AudioFile.new("",0,100) unless
      !File.symlink?(path) && [st.size,st.mtime,st.ctime]==scoped[:stamp]
    name=scoped[:name]
    RPG::AudioFile.new(victory ? "../../Audio/BGM/"+name : name,85,100)
  rescue SystemCallError
    RPG::AudioFile.new("",0,100)
  end

  def self.prepare!(mode:,audio:,crypto:,approved_copy:)
    return false unless approved_copy.equal?(true) && REQUIRED.key?(mode) &&
      !@ready && crypto.respond_to?(:sha256)
    config={}
    REQUIRED.fetch(mode).each do |key|
      signed=audio[key]
      return false unless signed.is_a?(Hash)
      files={}
      keys=key==:guardian ? [:battle] : [:battle,:victory]
      keys.each do |purpose|
        row=signed[purpose]
        return false unless row.is_a?(Hash)
        name,digest=row.values_at(:name,:sha256)
        return false unless /\A[ \w().-]+\.ogg\z/.match?(name.to_s) &&
          /\A[a-f0-9]{64}\z/.match?(digest.to_s)
        path="Audio/BGM/#{name}"
        return false unless File.file?(path) && !File.symlink?(path)
        st=File.stat(path)
        return false unless (5..32_000_000).cover?(st.size)
        b=File.binread(path,32_000_001)
        return false unless b.bytesize==st.size && b.start_with?("OggS") && crypto.sha256(b)==digest
        files[purpose]={name:name.freeze,stamp:[st.size,st.mtime,st.ctime].freeze}.freeze
      end
      config[key]=files.freeze
    end
    @issued ||= {}
    @issued[mode]=config.freeze
  rescue SystemCallError
    false
  end

  def self.install!(prepared:,admit:,approved_copy:)
    return false unless approved_copy.equal?(true) && !@ready && @issued &&
      prepared.is_a?(Hash) && !prepared.empty? && admit.respond_to?(:call) &&
      defined?(PaldeaAndroidGymDuel)
    config={}
    prepared.each do |mode,part|
      return false unless REQUIRED.key?(mode) && @issued[mode].equal?(part) &&
        (part.keys & config.keys).empty?
      config.merge!(part)
    end
    @admit=admit
    @ready=config.freeze
    @issued.clear
    eigenclass=PaldeaAndroidGymDuel.singleton_class
    eigenclass.prepend(Bridge) unless eigenclass.ancestors.include?(Bridge)
    true
  rescue SystemCallError
    false
  end

  module Bridge
    def owner?(type)
      return true if PaldeaAndroidEndgameScope.owned_category(type)
      super
    end
    def cue(victory)
      active=scope
      key=PaldeaAndroidEndgameScope.owned_category(active[:trainer].trainer_type) if active
      return PaldeaAndroidEndgameScope.cue(key,victory) if key
      super
    end
  end
end
