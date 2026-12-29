# Verified candidate, armed during production preload, bound at genuine Finale mount.
module MapIDGalarTypeNullMemoriesBoot
 extend self
 PATH="Data/blue-galar-post-g5/MapIDGalarTypeNullMemories.rb".freeze
 SHA="90504b08917eb4605f71046e54a6ae941273dd944cf89dd281b3400831349c96".freeze
 BRIDGE="Data/blue-galar-post-g5/PostG5Bridge.rb".freeze
 BRIDGE_SHA="62fad5c6580507dbcd2676bff1fcf1bc49cc09eac45fc0410fdb0c5bc665fee6".freeze
 def ready?; @ready==true; end
 def valid_file?(p,h)
  File.file?(p) && BlueMapIDKalosStartSeal.crypto.sha256(File.binread(p)).downcase==h
 end
 def note(s);Paldea02.note(s);end
 def arm!
  return true if @armed
  return false unless defined?(MapIDGalarPostG5Bridge)&&MapIDGalarPostG5Bridge.bound?
  raise "Memories boot source pin" unless valid_file?(PATH,SHA)&&valid_file?(BRIDGE,BRIDGE_SHA)
  raise "production Finale bridge unavailable" unless defined?(MapIDGalarPostG5Bridge)&&MapIDGalarPostG5Bridge.respond_to?(:mount_finale!)
  load PATH
  raise "Memories proof source changed" unless MapIDGalarTypeNullMemories.sources_ok?
  MapIDGalarPostG5Bridge.singleton_class.prepend(MountHook) unless MapIDGalarPostG5Bridge.singleton_class.ancestors.include?(MountHook)
  @armed=true
  note("MAPID_GALAR_TYPENULL_MEMORIES_ARMED exact source; gift waits genuine Finale mount")
  true
 rescue StandardError,ScriptError=>e
  note("MAPID_GALAR_TYPENULL_MEMORIES_REFUSED #{e.class}: #{e.message}")
  false
 end
 def after_native_mount!
  return true if ready?
  return false unless @armed
  raise "actual mounted Finale required" unless MapIDGalarPostG5Bridge.bound? && MapIDGalarPostG5Bridge.exact_eight_badges? && MapIDGalarFinaleMount.mounted?
  raise "Memories install refused" unless valid_file?(PATH,SHA)&&MapIDGalarTypeNullMemories.install!
  @ready=true
  note("MAPID_GALAR_TYPENULL_MEMORIES_READY 17 exact native IDs; original gift owner receipt; no duplicate")
  true
 rescue StandardError,ScriptError=>e
  note("MAPID_GALAR_TYPENULL_MEMORIES_REFUSED #{e.class}: #{e.message}")
  false
 end
 module MountHook
  def mount_finale!(*a,&b)
   result=super
   MapIDGalarTypeNullMemoriesBoot.after_native_mount! if result
   result
  end
 end
end
module MapIDGalarTypeNullMemoriesBoot::DeferredArm
 def note(message)
  result=super
  MapIDGalarTypeNullMemoriesBoot.arm! if message.to_s.start_with?("MAPID_GALAR_POST_G5_READY")
  result
 end
end
Paldea02.singleton_class.prepend(MapIDGalarTypeNullMemoriesBoot::DeferredArm) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarTypeNullMemoriesBoot::DeferredArm)
MapIDGalarTypeNullMemoriesBoot.arm!
