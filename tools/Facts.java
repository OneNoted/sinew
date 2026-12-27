import java.io.*;
import java.nio.file.*;
import java.util.*;
import net.minecraft.core.*;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.item.component.ItemAttributeModifiers;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

public final class Facts {
    static final Map<List<AABB>, Integer> shapes = new LinkedHashMap<>();

    static int flags(BlockState state) {
        var fluid = state.getFluidState();
        var block = state.getBlock();
        var world = EmptyBlockGetter.INSTANCE;
        var pos = BlockPos.ZERO;
        int flags = 1;
        if (fluid.is(FluidTags.WATER)) flags |= 2;
        if (fluid.is(FluidTags.LAVA)) flags |= 4;
        if (fluid.isSource()) flags |= 8;
        if (state.canBeReplaced()) flags |= 16;
        if (block instanceof FallingBlock) flags |= 32;
        if (state.hasBlockEntity()) flags |= 64;
        if (state.requiresCorrectToolForDrops()) flags |= 128;
        if (block.hasDynamicShape()) flags |= 256;
        if (!fluid.isEmpty()) flags |= 512;
        if (block instanceof InfestedBlock) flags |= 1024;
        if (block instanceof CropBlock) flags |= 2048;
        if (block instanceof BonemealableBlock) flags |= 4096;
        if (state.canOcclude()) flags |= 8192;
        if (Block.isShapeFullBlock(state.getShape(world, pos))) flags |= 16384;
        for (var face : Direction.values())
            if (state.isFaceSturdy(world, pos, face)) flags |= 32768 << face.get3DDataValue();
        return flags;
    }

    static int shape(List<AABB> boxes) {
        return shapes.computeIfAbsent(boxes, key -> shapes.size());
    }

    static void blocks(DataOutputStream out) throws IOException {
        var blocks = BuiltInRegistries.BLOCK;
        out.writeInt(blocks.size());
        for (var block : blocks) {
            var tags = block.defaultBlockState().tags().map(t -> t.location().toString()).sorted().toList();
            out.writeInt(tags.size());
            for (var tag : tags) out.writeUTF(tag);
        }
        out.writeInt(Block.BLOCK_STATE_REGISTRY.size());
        int id = 0;
        for (var state : Block.BLOCK_STATE_REGISTRY) {
            if (Block.getId(state) != id++) throw new IOException("Non-contiguous state ids");
            var name = state.toString().replace("Block{", "").replace("}", "");
            out.writeUTF(name);
            out.writeInt(blocks.getId(state.getBlock()));
            out.writeInt(flags(state));
            out.writeFloat(state.getDestroySpeed(EmptyBlockGetter.INSTANCE, BlockPos.ZERO));
            out.writeInt(shape(state.getCollisionShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO).toAabbs()));
            out.writeInt(shape(state.getShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO).toAabbs()));
        }
        out.writeInt(shapes.size());
        for (var boxes : shapes.keySet()) {
            out.writeInt(boxes.size());
            for (var box : boxes)
                for (double v : new double[]{box.minX, box.minY, box.minZ, box.maxX, box.maxY, box.maxZ})
                    out.writeFloat((float)v);
        }
    }

    static void items(DataOutputStream out) throws IOException {
        var items = BuiltInRegistries.ITEM;
        out.writeInt(items.size());
        for (var item : items) {
            var stack = item.getDefaultInstance();
            out.writeUTF(items.getKey(item).toString());
            out.writeInt(stack.getMaxStackSize());
            out.writeInt(stack.getMaxDamage());
            var food = stack.get(DataComponents.FOOD);
            out.writeInt(food == null ? 0 : food.nutrition());
            out.writeFloat(food == null ? 0 : food.saturation());
            var attrs = stack.getOrDefault(DataComponents.ATTRIBUTE_MODIFIERS, ItemAttributeModifiers.EMPTY).modifiers();
            out.writeInt(attrs.size());
            for (var attr : attrs) {
                out.writeUTF(attr.attribute().getRegisteredName());
                out.writeUTF(attr.slot().getSerializedName());
                out.writeInt(attr.modifier().operation().ordinal());
                out.writeDouble(attr.modifier().amount());
            }
            var tool = stack.get(DataComponents.TOOL);
            out.writeBoolean(tool != null);
            if (tool == null) continue;
            out.writeInt(tool.damagePerBlock());
            for (var block : BuiltInRegistries.BLOCK) {
                var state = block.defaultBlockState();
                out.writeFloat(stack.getDestroySpeed(state));
                out.writeBoolean(stack.isCorrectToolForDrops(state));
            }
        }
    }

    public static void write(Path file) throws IOException {
        try (var out = new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(file)))) {
            out.writeUTF("sinew-1/26.4.1");
            blocks(out);
            items(out);
            var types = BuiltInRegistries.ENTITY_TYPE;
            out.writeInt(types.size());
            for (var type : types) {
                var size = type.getDimensions();
                out.writeUTF(types.getKey(type).toString());
                out.writeFloat(size.width());
                out.writeFloat(size.height());
                out.writeFloat(size.eyeHeight());
            }
        }
    }

    public static void main(String[] args) throws Exception {
        net.minecraft.server.Main.main(new String[]{"nogui"});
        while (!Files.exists(Path.of("ready"))) Thread.sleep(100);
        write(Path.of("writing"));
        Files.move(Path.of("writing"), Path.of("facts"));
    }
}
