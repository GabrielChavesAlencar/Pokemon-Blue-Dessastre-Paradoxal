# Candidate-only engine boot entry. Do not install this from the title menu.
# This source has no candidate pin on its own, registers no global callbacks
# on require, and never opens, migrates or rewrites save files.
require "json"
module BlueGalarOpeningLifecycleV2
  SCHEMA="blue-galar-opening-qa-v2".freeze
  START=[7021,7,7].freeze
  EVENTS={
    7000=>[1,2,3,7022,7210],7001=>[2,7241,7243,7251],7011=>[7261,7262,7263,7264,7265],
    7012=>[7252,7253],7021=>[1,7208],7022=>[7022,7201,7202,7203,7204,7205,7206,7207,7211,7212],
    7024=>[7242,7281],7025=>[7254],7098=>[7244,7282]
  }.transform_values(&:freeze).freeze
  CORE=(%w[Data/MapInfos.rxdata Data/Tilesets.rxdata Data/map_connections.dat
            Data/regional_dexes.dat Data/encounters.dat Data/trainers.dat Data/trainer_types.dat
            Graphics/Characters/NPC_SWSH_Leon.png Graphics/Characters/NPC_SWSH_Mom.png
            Graphics/Characters/Followers/WOOLOO.png Audio/SE/Cries/WOOLOO.ogg] +
        EVENTS.keys.map{|id|"Data/Map#{id}.rxdata"}).sort.freeze
  EXTRA_DONOR=%w[Graphics/Characters/Followers/SKWOVET.png Graphics/Characters/Followers/ROOKIDEE.png
    Graphics/Characters/Followers/NICKIT.png Graphics/Pokemon/Front/ZACIAN.png Graphics/Pokemon/Front/ZAMAZENTA.png
    Graphics/Characters/Object\ ball.png].freeze
  MAX_FILE=16*1024*1024
  MAX_TOTAL=48*1024*1024

  # A boot caller from an isolated, reviewed build supplies the pin and the
  # real observers, then installs RegionStartBridge. A menu call never boots.
  def self.boot!(root:,manifest:,pin:,digest:,role_probe:,mount_weald:,mount_wedgehurst:,runtime_ready:)
    return false if @begun || !defined?(BlueGalarApprovedOpening) ||
      ![digest,role_probe,mount_weald,mount_wedgehurst,runtime_ready].all?{|v|v.is_a?(Proc)} ||
      !hex?(pin) || !manifest.is_a?(String) || manifest.bytesize>32_768 || digest.call(manifest)!=pin ||
      !defined?(EventHandlers) || !EventHandlers.respond_to?(:add)
    cfg=JSON.parse(manifest)
    return false unless cfg.is_a?(Hash) && cfg.keys.sort==%w[files maps schema spawn] &&
      cfg["schema"]==SCHEMA && cfg["spawn"]==START &&
      cfg["maps"]==EVENTS.transform_keys(&:to_s) && cfg["files"].is_a?(Hash) &&
      cfg["files"].size.between?(CORE.size+EXTRA_DONOR.size,64) &&
      ((CORE+EXTRA_DONOR)-cfg["files"].keys).empty?
    base=File.realpath(root)
    return false unless File.directory?(base)&&!File.symlink?(root)
    total=0
    files_ok=cfg["files"].all? do |rel,hash|
      next false unless hex?(hash)&&safe_asset?(rel)
      cur=base
      plain=rel.split("/").all? do |part|
        cur=File.join(cur,part)
        !File.symlink?(cur)
      end
      next false unless plain&&File.file?(cur)&&File.realpath(cur).start_with?(base+File::SEPARATOR)
      size=File.size(cur)
      total+=size
      next false unless size.between?(1,MAX_FILE)&&total<=MAX_TOTAL
      bytes=File.binread(cur,size+1)
      bytes.bytesize==size&&digest.call(bytes)==hash
    end
    return false unless files_ok&&role_probe.call(base,cfg,EVENTS)==true
    @begun=true
    # No old save object is read or initialized here. Both attached modules
    # must respect this inert-until-published gate in their real callbacks.
    gate=-> { @published==true&&runtime_ready.call==true }
    return false unless mount_weald.call(base,cfg,gate)==true&&mount_wedgehurst.call(base,cfg,gate)==true
    return false unless BlueGalarApprovedOpening.attach!(
      meeting:{map:7001,id:2,xy:[14,41],approach:[14,42],direction:8},
      yard:{map:7000,id:2,xy:[42,15],approach:[42,16],direction:8},scope_ready:gate)
    return false unless runtime_ready.call==true
    @readiness=gate
    @published=true
  rescue StandardError
    false
  end

  def self.preview_spawn
    @readiness&.call == true ? START.dup : nil
  rescue StandardError
    nil
  end

  def self.boot_attempted?; @begun==true; end

  def self.hex?(s); s.is_a?(String)&&s.match?(/\A[0-9a-f]{64}\z/); end
  def self.safe_asset?(rel)
    CORE.include?(rel) || EXTRA_DONOR.include?(rel) || rel.is_a?(String)&&rel.match?(%r{\AGraphics/(Tilesets|Characters|Trainers)/[A-Za-z0-9_]+\.png\z})
  end
  private_class_method :hex?,:safe_asset?

  module RegionStartBridge
    def galar_spawn
      point=BlueGalarOpeningLifecycleV2.preview_spawn
      return point if point||BlueGalarOpeningLifecycleV2.boot_attempted?
      super
    end
    def begin_galar_opening!
      return super unless BlueGalarOpeningLifecycleV2.boot_attempted?
      return false unless BlueGalarOpeningLifecycleV2.preview_spawn&&@new_game==true&&
        $game_map&&$game_player&&[$game_map.map_id,$game_player.x,$game_player.y]==START
      BlueGalarApprovedOpening.start_prologue!
    end
  end
end
