# An Action contact in a sealed Wyndon, Tower or Plant room does not grant
# progress itself. The active finale cursor and genuine host witness both decide.
module BlueGalarFinaleContacts
  PINS={}.freeze
  INDEXED_PINS={}.freeze
  INDEXED_MAPS={wyndon_cup:7036,plant_rose:7035}.freeze
  ROLES={
    wyndon_cup:[7650,[:semifinal_marnie,:semifinal_hop,:finals_bede,:finals_nessa,:finals_variant,
                     :finals_raihan,:broadcast,:champion_leon]],
    rose_lift:[7651,[:tower_elevator]],oleana:[7652,[:oleana,:leon_reunited]],plant_rose:[7653,[:chairman_rose]]
  }.transform_values{|r|[r.first,r.last.freeze].freeze}.freeze

  def self.publish!(cohort:,roles:,finale:,owner:,verify_map:,scene_driver:,isolated:)
    return false if @roles||!PINS.key?(cohort)||!roles.is_a?(Hash)||roles.keys.sort!=ROLES.keys.sort||
      ![:next_event,:observe].all?{|f|finale.respond_to?(f)}||
      ![owner,verify_map,scene_driver,isolated].all?{|f|f.is_a?(Proc)}||isolated.call!=true
    locked=roles.to_h do |name,row|
      return false unless row.is_a?(Hash)&&row.keys.sort==[:face,:id,:map,:sha256,:sprite,:stand,:xy]&&
        row[:id]==ROLES[name][0]&&row[:map].is_a?(Integer)&&row[:map].between?(7000,7999)&&[2,4,6,8].include?(row[:face])&&
        row[:sha256].is_a?(String)&&row[:sha256].match?(/\A[0-9a-f]{64}\z/)&&
        row[:sprite].is_a?(String)&&row[:sprite].match?(/\ABlueGalar[A-Za-z0-9]+QA\z/)&&
        [row[:xy],row[:stand]].all?{|a|a.is_a?(Array)&&a.size==2&&a.all?{|v|v.is_a?(Integer)&&v>=0}}
      [name,row.transform_values{|v|v.is_a?(String)||v.is_a?(Array) ? v.dup.freeze : v}.freeze]
    end.freeze
    return false unless locked.values.map{|r|r[:map]}.uniq.length==4
    lines=locked.sort.map{|k,v|[k,v[:map],v[:id],v[:sprite],*v[:xy],*v[:stand],v[:face],v[:sha256]].join(",")}
    return false unless BlueGalarRailEngineEnvelope.sha256("galar:g06:finale-contacts:v1\n"+lines.join("\n"))==PINS[cohort]
    @finale,@owner,@verify,@driver,@isolated=finale,owner,verify_map,scene_driver,isolated
    @roles=locked
    true
  end
  # The two already indexed rooms can be proved independently without giving
  # the unnumbered Tower lift/office roles guessed authority.
  def self.publish_indexed!(cohort:,roles:,catalog_sha:,finale:,owner:,verify_map:,scene_driver:,isolated:)
    require "digest"
    return false if @roles||!INDEXED_PINS.key?(cohort)||!roles.is_a?(Hash)||
      roles.keys.sort!=INDEXED_MAPS.keys.sort||!catalog_sha.is_a?(String)||!catalog_sha.match?(/\A[a-f0-9]{64}\z/)||
      ![:next_event,:observe].all?{|f|finale.respond_to?(f)}||
      ![owner,verify_map,scene_driver,isolated].all?{|f|f.is_a?(Proc)}||isolated.call!=true
    locked=roles.to_h do |name,row|
      return false unless row.is_a?(Hash)&&row.keys.sort==[:face,:id,:map,:sha256,:sprite,:stand,:xy]&&
        row[:id]==ROLES.fetch(name)[0]&&row[:map]==INDEXED_MAPS.fetch(name)&&[2,4,6,8].include?(row[:face])&&
        row[:sha256].is_a?(String)&&row[:sha256].match?(/\A[0-9a-f]{64}\z/)&&
        row[:sprite].is_a?(String)&&row[:sprite].match?(/\ABlueGalar[A-Za-z0-9]+QA\z/)&&
        [row[:xy],row[:stand]].all?{|a|a.is_a?(Array)&&a.size==2&&a.all?{|v|v.is_a?(Integer)&&v>=0}}
      [name,row.transform_values{|v|v.is_a?(String)||v.is_a?(Array) ? v.dup.freeze : v}.freeze]
    end.freeze
    lines=locked.sort.map{|k,v|[k,v[:map],v[:id],v[:sprite],*v[:xy],*v[:stand],v[:face],v[:sha256]].join(",")}
    seal=Digest::SHA256.hexdigest(["galar:g06:finale-indexed:v1",catalog_sha,*lines].join("\n"))
    return false unless seal==INDEXED_PINS.fetch(cohort)
    @finale,@owner,@verify,@driver,@isolated=finale,owner,verify_map,scene_driver,isolated
    @roles=locked
    true
  end
  def self.offer(role,i)
    return false if @busy||!@roles||!@roles.key?(role)||@isolated.call!=true||!contact?(role,i)
    identity=@owner.call
    stage=@finale.next_event
    return false unless identity.is_a?(Array)&&identity.size==4&&$player&&
      identity[0].equal?($PokemonGlobal)&&identity[1].equal?($player)&&
      identity[2]==$player.id&&identity[3].is_a?(Integer)&&ROLES.fetch(role)[1].include?(stage)
    @busy=true
    begun=true
    witness=@driver.call(role,stage,i,identity)
    return false unless witness.is_a?(Hash)&&@owner.call==identity&&@finale.next_event==stage&&contact?(role,i)
    @finale.observe(stage,witness)==true
  ensure
    @busy=false if begun
  end
  def self.contact?(key,i)
    row=@roles.fetch(key)
    live=$game_map
    return false unless live&&live.map_id==row[:map]&&@isolated.call==true&&@verify.call(live,row[:map],row[:sha256])==true&&
      $game_system&&i&&i.equal?($game_system.map_interpreter)&&i.running?&&$game_temp&&!$game_temp.in_battle&&
      !$game_temp.player_transferring&&$game_player&&[$game_player.x,$game_player.y,$game_player.direction]==[*row[:stand],row[:face]]
    e=i.get_self
    e&&e.equal?(live.events[row[:id]])&&e.map_id==row[:map]&&e.id==row[:id]&&e.name=="GALAR_G06_FINALE_"+key.to_s.upcase&&
      e.character_name==row[:sprite]&&e.trigger==0&&[e.x,e.y]==row[:xy]&&e.list.equal?(i.instance_variable_get(:@list))
  end
  private_class_method :contact?
end
