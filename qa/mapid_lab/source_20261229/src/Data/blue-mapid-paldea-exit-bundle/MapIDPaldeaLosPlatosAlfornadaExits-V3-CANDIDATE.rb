# INACTIVE representative LosPlatos/Alfornada same-area extension; reuses exact existing native movement/transfer receipt.
module MapIDPaldeaLosPlatosAlfornadaExits
 extend self
 ROWS=[[8001,29130,50,38,0,20,1,20,8012,27,27,4],[8012,29131,81,52,28,27,27,27,8001,1,20,6],[8010,29132,113,56,71,35,70,35,8017,31,42,6],[8017,29133,62,60,30,42,31,42,8010,70,35,4],[8010,29134,113,56,71,36,70,36,8017,31,43,6],[8017,29135,62,60,30,43,31,43,8010,70,36,4]].map(&:freeze).freeze
 PINS={"Data/blue-paldea-opening/Map8001.rxdata"=>"8fe17f6b782446e4a94c8e4faeb7c1d6bfd032f73ccc0ab6657b9c7c6ce740fe","Data/blue-paldea-opening/Map8012.rxdata"=>"364b49bb68a227edd382f64ec1904127822e56e3d5d0945d444da9435f5d6673","Data/blue-paldea-campaign-android/Map8010.rxdata"=>"e108d9ca90050cbba4bacf3b1289db8c49cc25994c30cb0a00f5555ff5ac8cef","Data/blue-paldea-campaign-android/Map8017.rxdata"=>"ddff1bbe67e4cab3c163656774006aa319827705602614bc1a1ba585002befdf","Data/blue-mapid-paldea-connections/MapIDPaldeaConnections.rb"=>"2718450f5cd6eb77ca9f27c1f8f81be87e76a6296d38429a7f9161b9f20607a7","Data/blue-mapid-paldea-touch/MapIDPaldeaTouch.rb"=>"7e866a3778f309eb284575ec082b20021eb925171d4893dec28212c357b84645"}.freeze
 def ready?;@ready==true;end
 def yes(x,m);raise "Los Platos Alfornada exit #{m}" unless x;true;end
 def reservation_free?(mid,xy)
   return false unless defined?(PaldeaL6FieldG28::ROWS)&&MapIDPaldeaArtazonAdditionalExits.raid_rows
   PaldeaL6FieldG28::ROWS.none?{|r|r[1]==mid&&[r[5,2],r[7,2]].include?(xy)}&&
     MapIDPaldeaArtazonAdditionalExits.raid_rows.none?{|r|r["map_id"]==mid&&[[r["x"],r["y"]],[r["front_x"],r["front_y"]]].include?(xy)}
 end
 def pair_current_safe?(row)
   return false unless row&&reservation_free?(row[0],row[4,2])&&reservation_free?(row[0],row[6,2])&&reservation_free?(row[8],row[9,2])
   reverse=ROWS.find{|r|r[0]==row[8]&&r[8]==row[0]&&r[6,2]==row[9,2]&&r[9,2]==row[6,2]}
   reverse&&reservation_free?(reverse[0],reverse[4,2])
 end
 module Scope
  def cross?(eid,event)
    row=MapIDPaldeaLosPlatosAlfornadaExits::ROWS.find{|r|$game_map&&r[0]==$game_map.map_id&&r[1]==eid}
    return false if row&&(!MapIDPaldeaLosPlatosAlfornadaExits.ready?||!MapIDPaldeaLosPlatosAlfornadaExits.pair_current_safe?(row))
    super
  end
 end
 def install!
  return true if ready?
  return false if @busy||!defined?(MapIDPaldeaConnections)||!MapIDPaldeaConnections.installed?||!defined?(MapIDPaldeaTagtreeEast3Link)||!MapIDPaldeaTagtreeEast3Link.ready?||!defined?(PaldeaL6FieldG28::ROWS)||!MapIDPaldeaArtazonAdditionalExits.raid_rows
  @busy=true
  begin
   f=MapIDPaldeaEventFixes;c=MapIDPaldeaConnections
   yes(f.installed?&&PINS.all?{|p,h|f.sha256_file(p)==h},"exact prior source pins")
   old=c::NEW_SEAMS;old_rows=f::ROWS;appended=false
   yes(old.size==24&&ROWS.size==6&&ROWS.map{|r|r[0,2]}.uniq.size==6,"prior Artazon and Tagtree 24 plus six exact new lanes")
   new_rows=old_rows.dup
   ROWS.each do |r|
    key=r[0,2].freeze;yes(!new_rows.key?(key)&&!old.any?{|x|x[0,2]==key}&&pair_current_safe?(r),"unique lane plus current item/raid reservations")
    yes(ROWS.any?{|a|a[0]==r[8]&&a[8]==r[0]&&a[6,2]==r[9,2]&&a[9,2]==r[6,2]},"exact reciprocal stance")
    new_rows[key]=c.seam_row(r)
   end
   # Only in-memory append. Original connector rows/events and geometry are unchanged.
   c.send(:remove_const,:NEW_SEAMS);c.const_set(:NEW_SEAMS,(old+ROWS).freeze)
   f.send(:remove_const,:ROWS);f.const_set(:ROWS,new_rows.freeze);appended=true
   c.singleton_class.prepend(Scope) unless c.singleton_class.ancestors.include?(Scope)
   @ready=true
   $map_factory.maps.each{|map|c.mount_new!(map)} if $map_factory&&$map_factory.respond_to?(:maps)
   Paldea02.note("PALDEA_LOSPLATOS_ALFORNADA_EXITS_READY 3 reciprocal representative dry lanes")
   true
  rescue StandardError,ScriptError=>e
   @ready=false
   if appended
    if $map_factory&&$map_factory.respond_to?(:maps)
     $map_factory.maps.each do |live|
      raw=live.instance_variable_get(:@map)
      ROWS.select{|z|z[0]==live.map_id}.each do |z|
       eid=z[1];name=c.seam_name(z)
       live.events.delete(eid) if live.events[eid]&&live.events[eid].name==name&&[live.events[eid].x,live.events[eid].y]==z[4,2]
       raw.events.delete(eid) if raw&&raw.events[eid]&&raw.events[eid].name==name&&[raw.events[eid].x,raw.events[eid].y]==z[4,2]
      end
     end
    end
    c.send(:remove_const,:NEW_SEAMS);c.const_set(:NEW_SEAMS,old)
    f.send(:remove_const,:ROWS);f.const_set(:ROWS,old_rows)
   end
   Paldea02.fail_at("PALDEA_LOSPLATOS_ALFORNADA_EXITS_REFUSED",e);false
  ensure
   @busy=false
  end
 end
 module Boot
  def note(message)
   r=super
   MapIDPaldeaLosPlatosAlfornadaExits.install! if message.to_s.start_with?("PALDEA_TAGTREE_EAST3_LINK_READY","PALDEA_FASTBOOT_FINISH")
   r
  end
 end
 def install_boot!
  Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
  install!
 end
end
