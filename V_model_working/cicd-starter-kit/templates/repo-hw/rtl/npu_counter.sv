// npu_counter - bộ đếm job có enable và wrap (block ví dụ của template). @trace NPU_DD_0301
module npu_counter #(parameter int W = 4) (
  input  logic         clk,
  input  logic         rst_n,
  input  logic         en,
  output logic [W-1:0] count
);
  always_ff @(posedge clk or negedge rst_n)
    if (!rst_n)  count <= '0;
    else if (en) count <= count + 1'b1;
endmodule
