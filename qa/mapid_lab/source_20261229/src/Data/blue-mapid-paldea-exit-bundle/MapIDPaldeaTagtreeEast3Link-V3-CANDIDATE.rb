# INACTIVE Tagtree East3 reciprocal road extension; reuses exact existing native movement/transfer receipt.
module MapIDPaldeaTagtreeEast3Link
 extend self
 ROWS=[[8038,29120,67,49,66,8,65,8,8023,19,5,6],[8023,29121,139,57,18,5,19,5,8038,65,8,4],[8038,29122,67,49,66,9,65,9,8023,19,6,6],[8023,29123,139,57,18,6,19,6,8038,65,9,4],[8038,29124,67,49,66,10,65,10,8023,20,7,6],[8023,29125,139,57,19,7,20,7,8038,65,10,4]].map(&:freeze).freeze
 PINS={"Data/blue-paldea-campaign-android/Map8038.rxdata"=>"0ecafd4e652b3015aced36d3aca511b0a060f21e1f49fb9bc0f207c59765b656","Data/blue-paldea-campaign-android/Map8023.rxdata"=>"2a9100ba2860c106d3d08efb5d119d35ccef9db4f05aafd2af5c7a409f88c5f7","Data/blue-mapid-paldea-connections/MapIDPaldeaConnections.rb"=>"2718450f5cd6eb77ca9f27c1f8f81be87e76a6296d38429a7f9161b9f20607a7","Data/blue-mapid-paldea-touch/MapIDPaldeaTouch.rb"=>"7e866a3778f309eb284575ec082b20021eb925171d4893dec28212c357b84645"}.freeze
 def ready?;@ready==true;end
 def yes(x,m);raise "Tagtree East3 exit #{m}" unless x;true;end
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
    row=MapIDPaldeaTagtreeEast3Link::ROWS.find{|r|$game_map&&r[0]==$game_map.map_id&&r[1]==eid}
    return false if row&&(!MapIDPaldeaTagtreeEast3Link.ready?||!MapIDPaldeaTagtreeEast3Link.pair_current_safe?(row))
    super
  end
 end
 def install!
  return true if ready?
  return false if @busy||!defined?(MapIDPaldeaConnections)||!MapIDPaldeaConnections.installed?||!defined?(MapIDPaldeaArtazonAdditionalExits)||!MapIDPaldeaArtazonAdditionalExits.ready?||!defined?(PaldeaL6FieldG28::ROWS)||!MapIDPaldeaArtazonAdditionalExits.raid_rows
  @busy=true
  begin
   f=MapIDPaldeaEventFixes;c=MapIDPaldeaConnections
   yes(f.installed?&&PINS.all?{|p,h|f.sha256_file(p)==h},"exact prior source pins")
   old=c::NEW_SEAMS;old_rows=f::ROWS;appended=false
   yes(old.size==18&&ROWS.size==6&&ROWS.map{|r|r[0,2]}.uniq.size==6,"prior Artazon 18 and six new exact directional lanes")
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
   Paldea02.note("PALDEA_TAGTREE_EAST3_LINK_READY 3 reciprocal dry road lanes; no Navi access changes")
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
   Paldea02.fail_at("PALDEA_TAGTREE_EAST3_LINK_REFUSED",e);false
  ensure
   @busy=false
  end
 end
 module Boot
  def note(message)
   r=super
   MapIDPaldeaTagtreeEast3Link.install! if message.to_s.start_with?("PALDEA_ARTAZON_ADDITIONAL_EXITS_READY","PALDEA_FASTBOOT_FINISH")
   r
  end
 end
 def install_boot!
  Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
  install!
 end
end
